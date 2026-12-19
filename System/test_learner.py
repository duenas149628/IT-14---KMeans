import sqlite3
import unittest
import pandas as pd
import numpy as np
import json
from unittest.mock import patch
import app as backend
from learner import answers


class LearnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        df=pd.DataFrame(np.random.default_rng(42).integers(1,100,(80,6)),columns=backend.FEATURES)
        cls.results=json.dumps(backend.analyze(df,"Apriori"))

    def setUp(self):
        db=sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.row_factory=sqlite3.Row
        db.executescript("""
        CREATE TABLE users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,password_hash TEXT,role TEXT);
        CREATE TABLE assessments(id INTEGER PRIMARY KEY,user_id INTEGER,run_id INTEGER,course_period TEXT,answers TEXT,report TEXT,created_at TEXT);
        CREATE TABLE runs(id INTEGER PRIMARY KEY,algorithm TEXT,results TEXT);
        """)
        db.execute("INSERT INTO runs VALUES (1,'Apriori',?)",(self.results,))
        def query(sql,args=(),insert=False):
            cursor=db.execute(sql.replace("%s","?"),args)
            return cursor.lastrowid if insert else [dict(row) for row in cursor]
        mock=patch.object(backend,"query",query)
        mock.start()
        self.addCleanup(mock.stop)
        self.c=backend.app.test_client()
        self.c.get("/assessment")
        self.form=dict(period="IT14",attempts="0",days="25",clicks="500",score="75",required="10",submitted="8",ontime="4",estimated="on")

    def post(self,path,**kwargs):
        with self.c.session_transaction() as session:
            kwargs["csrf"]=session["csrf"]
        return self.c.post(path,data=kwargs,follow_redirects=True)

    def test_flow(self):
        result=self.post("/assessment",**self.form)
        self.assertIn(b"Approximate profile",result.data)
        self.assertIn(b"80.0",result.data)
        self.assertIn(b"50.0",result.data)
        self.assertIn("attachment",self.c.get("/result?download=1").headers["Content-Disposition"])
        user=dict(email="test@example.org",password="test-account-only")
        self.assertIn(b"Save to history",self.post("/register",role="admin",**user).data)
        self.assertEqual(self.c.post("/api/runs",headers={"X-IT14":"train"}).status_code,403)
        self.assertIn(b"private history",self.post("/result").data)
        self.assertIn(b"IT14",self.c.get("/history").data)
        self.post("/sign-out")
        self.post("/register",email="another@example.org",password="another-account")
        self.assertEqual(self.c.get("/history/1?download=1").status_code,404)
        self.post("/sign-out")
        self.post("/sign-in",**user)
        self.assertEqual(self.c.get("/history/1").status_code,200)

    def test_bad_inputs(self):
        for name,value in [("submitted","12"),("score","nan"),("ontime","9"),("days",""),("required","0"),("clicks","0")]:
            with self.assertRaises(ValueError):
                answers(dict(self.form,**{name:value}))

    def test_admin(self):
        response=backend.app.test_cli_runner().invoke(args=["create-admin","admin@example.org"],input="test-admin-only\ntest-admin-only\n")
        self.assertEqual(response.exit_code,0,response.output)
        self.post("/sign-in",email="admin@example.org",password="test-admin-only")
        self.assertEqual(self.c.get("/api/training-progress").status_code,200)


    def test_compare_and_download(self):
        self.post("/register",email="reader@example.org",password="new-student-password")
        for submitted in ("8","9"):
            self.post("/assessment",**dict(self.form,submitted=submitted))
            self.post("/result")
        self.assertIn(b"+10.00 pp",self.c.get("/history?first=1&second=2").data)
        self.assertIn(b"two different",self.c.get("/history?first=1&second=1").data)
        self.assertIn(b"two different",self.c.get("/history?first=1&second=999").data)
        report=self.c.get("/history/1?download=1")
        self.assertIn(b"80.0",report.data)
        self.assertIn(b"8 / 10",report.data)
        self.assertNotIn(b"reader@example",report.data)
        self.assertNotIn(b"csrf",report.data)
        self.assertIn("no-store",report.headers["Cache-Control"])

    def test_password_change(self):
        old="old-student-password"
        new="new-student-password"
        email="reader@example.org"
        self.post("/register",email=email,password=old)
        other=backend.app.test_client()
        other.set_cookie("courselens",self.c.get_cookie("courselens").value)
        self.assertEqual(other.get("/history").status_code,200)
        self.assertEqual(self.post("/account",current="wrong",password=new,confirm=new).status_code,400)
        self.assertEqual(self.post("/account",current=old,password=new,confirm="wrong").status_code,400)
        self.assertEqual(self.post("/account",current=old,password=new,confirm=new).status_code,200)
        self.assertEqual(other.get("/history").status_code,302)
        self.post("/sign-out")
        self.assertEqual(self.post("/sign-in",email=email,password=old).status_code,400)
        self.assertEqual(self.post("/sign-in",email=email,password=new).status_code,200)

