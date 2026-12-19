from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
import hmac
from app import app


class ApiTests(TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.headers = {"X-IT14": "train"}

    def as_admin(self):
        with self.client.session_transaction() as session:
            session["uid"]=1
            session["version"]=hmac.digest(app.secret_key,b"test","sha256").hex()
        identity=patch("app.query",side_effect=lambda *_:[{"id":1,"role":"admin","password_hash":"test"}])
        identity.start()
        self.addCleanup(identity.stop)

    def test_guest_blocked(self):
        self.assertEqual(self.client.post("/api/runs",headers=self.headers).status_code,403)

    def test_missing_column(self):
        self.as_admin()
        r = self.client.post("/api/runs", headers=self.headers,
                             data={"file":(BytesIO(b"previous_attempts\n0\n"), "wrong.csv")})
        self.assertEqual(r.status_code, 400)
        self.assertIn("resource_clicks", r.json["error"])

    def test_invalid_algorithm(self):
        self.as_admin()
        r = self.client.post("/api/runs", headers=self.headers, data={"algorithm":"unknown"})
        self.assertEqual(r.status_code, 400)

    def test_missing_header(self):
        self.as_admin()
        self.assertEqual(self.client.post("/api/runs").status_code, 403)

    @patch("app.query", return_value=[])
    def test_missing_run(self, query):
        self.assertEqual(self.client.get("/api/runs/123").status_code, 404)

