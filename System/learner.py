"""Optional accounts and individual enrollment profiles."""
import json
import hmac
from datetime import timedelta
import os
import re
import secrets
from pathlib import Path

import click
import mysql.connector
import numpy as np
from flask import abort, g, redirect, render_template, request, session, Response
from werkzeug.security import check_password_hash, generate_password_hash

from dataset import FEATURES

FIELDS = [
    ("attempts", "Previous attempts", "Earlier attempts at this course. Enter 0 for your first attempt."),
    ("days", "Active days", "Distinct days with at least one recorded click."),
    ("clicks", "Resource clicks", "Total clicks from your course activity report."),
    ("score", "Average coursework score", "Average of graded submissions, from 0 to 100. Exclude exams."),
    ("required", "Required assessments", "Coursework due, excluding exams and previously credited work."),
    ("submitted", "Submitted assessments", "How many required assessments you turned in."),
    ("ontime", "Submitted on time", "How many submissions met the deadline."),
]
LABELS = ["Previous attempts", "Active days", "Resource clicks", "Score / 100", "Completion (%)", "On time (%)"]


def answers(form):
    period = form.get("period", "").strip()
    if not period or len(period) > 120:
        raise ValueError("Enter a course and period using 120 characters or fewer.")
    values = {}
    for key, label, _ in FIELDS:
        raw = form.get(key, "").strip()
        if not raw and key in ("days", "clicks"):
            raise ValueError("Profile pending. Check your course activity report for days and clicks, or mark reasonable estimates below.")
        if not raw and key == "score":
            raise ValueError("A graded submission is needed. Leave the assessment pending until a score is available.")
        if key == "score":
            try:
                score = float(raw)
            except ValueError:
                score = -1
            if not 0 <= score <= 100:
                raise ValueError("Enter an average score between 0 and 100.")
            values[key] = score
        else:
            if not re.fullmatch(r"[0-9]{1,9}", raw):
                raise ValueError(f"{label} must be a nonnegative whole number of up to nine digits.")
            values[key] = int(raw)
    if not values["required"] or not values["submitted"]:
        raise ValueError("A comparable profile needs at least one required and one submitted, graded assessment.")
    if values["submitted"] > values["required"]:
        raise ValueError("Submitted assessments cannot exceed required assessments. Check both totals.")
    if values["ontime"] > values["submitted"]:
        raise ValueError("On-time submissions cannot exceed submitted assessments.")
    if values["days"] > values["clicks"] or (not values["days"] and values["clicks"]):
        raise ValueError("Check days and clicks. Each active day needs a click, and zero days means zero clicks.")
    return dict(values, period=period, estimated="estimated" in form)


def profile(a, model):
    x = [a[k] for k in ("attempts", "days", "clicks", "score")]
    x.extend([100*a["submitted"]/a["required"], 100*a["ontime"]/a["submitted"]])
    z = (np.array(x) - model["mean"]) / model["scale"]
    pc = (z - model["offset"]) @ np.asarray(model["axes"]).T
    group = int(np.linalg.norm(pc - model["centers"], axis=1).argmin()) + 1
    means = next(p for p in model["profiles"]["PCA-5"] if p["group"] == group)
    tips = {
        4: "List unfinished assessments and schedule one work block for each.",
        5: "Set a reminder two days before each deadline and aim to submit a day early.",
        3: "Review missed questions with a tutor before your next assessment.",
        1: "Schedule short study sessions across the week and check your activity report.",
    }
    gaps = {i:float(z[i]) for i in tips}
    priority = min(gaps, key=gaps.get)
    strength = max(gaps, key=gaps.get)
    flags = {"repeat attempt" if a["attempts"] else "first attempt"}
    for f,v in zip(FEATURES[1:],x[1:]):
        low, high = (model["ranges"][key][f] for key in ("lower","upper"))
        band = "low" if v < low or v == low < high else "high" if v > high or v == high > low else "middle"
        flags.add(f+" "+band)
    related = None
    for rule in model["rules"]:
        if set(rule["antecedents"].split(" & ")) <= flags and rule["consequents"] in flags:
            def readable(s):
                for f,label in zip(FEATURES,LABELS):
                    s = s.replace(f,label)
                return s
            related = f'Among records with {readable(rule["antecedents"])}, {rule["confidence"]:.1%} also showed {readable(rule["consequents"])}.'
            break
    return dict(estimated=a["estimated"],group=group, size=means["enrollments"], priority=priority, strength=strength,
                tip=tips[priority] if gaps[priority]<0 else "Keep your current routine and check your progress weekly.",
                maintain=gaps[priority]>=0, related=related, algorithm=model["algorithm"],
                rows=[[label,round(v,2),round(means[f],2),round(m,2)] for label,v,f,m in zip(LABELS,x,FEATURES,model["mean"])])


def group_description(values):
    attempts, days, clicks, score, completion, punctuality = map(lambda x: round(x, 2), values)
    if attempts >= 1:
        return "Returning learners", f"This group averaged {attempts:g} previous attempts at the same course."
    if completion < 60 and punctuality >= 75:
        return "Punctual but incomplete", f"This group submitted {completion:g}% of tasks, but {punctuality:g}% of submissions were on time."
    if completion < 60 and punctuality < 50:
        return "Missed and late work", f"This group submitted {completion:g}% of tasks and turned in {punctuality:g}% of submissions on time."
    if days >= 100 and completion >= 90:
        return "High activity and completion", f"This group averaged {days:g} active days and submitted {completion:g}% of tasks."
    if completion >= 90:
        return "Consistent completion", f"This group submitted {completion:g}% of required tasks on average."
    return f"{completion:g}% completion", f"This group averaged {days:g} active days and submitted {completion:g}% of required tasks."


def install(app, query):
    @app.template_global()
    def group_info(report):
        return group_description([row[2] for row in report["rows"]])

    folder = Path(os.environ["LOCALAPPDATA"]) / "IT14Analytics"
    folder.mkdir(exist_ok=True)
    key = folder / "session.key"
    if not key.exists():
        with key.open("xb") as out:
            out.write(secrets.token_bytes(32))
    app.secret_key = key.read_bytes()
    app.config.update(PERMANENT_SESSION_LIFETIME=timedelta(hours=8), SESSION_COOKIE_NAME="courselens", SESSION_COOKIE_SAMESITE="Lax")

    def sign_in(uid):
        stored = query("SELECT password_hash FROM users WHERE id=%s", (uid,))[0]
        session["uid"] = uid
        session["version"] = hmac.digest(app.secret_key, stored["password_hash"].encode(), "sha256").hex()
        session["csrf"] = secrets.token_urlsafe(24)

    @app.before_request
    def identity():
        g.user = None
        if request.endpoint in ("static","charts"):
            return
        if session.get("uid"):
            found = query("SELECT id,email,role,password_hash FROM users WHERE id=%s",(session["uid"],))
            if found:
                digest = hmac.digest(app.secret_key, found[0].pop("password_hash").encode(), "sha256").hex()
                if secrets.compare_digest(session.get("version",""), digest):
                    g.user = found[0]
            if not g.user:
                session.clear()
        g.admin = bool(g.user and g.user["role"] == "admin")
        if request.endpoint in ("train","training_progress") and not g.admin:
            return {"error":"Sign in with an administrator account to train models."},403
        if request.method=="POST" and request.endpoint!="train":
            if not session.get("csrf") or request.form.get("csrf")!=session["csrf"]:
                abort(400,"Reload the page and try again.")
        if request.method=="GET" and not request.path.startswith("/api/"):
            session.setdefault("csrf", secrets.token_urlsafe(24))

    @app.after_request
    def private(response):
        if request.endpoint not in ("static","charts"):
            response.headers["Cache-Control"]="no-store"
        return response

    def register(email,password,role):
        if not (role=="admin" and email=="admin") and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",email) or len(email)>254:
            raise ValueError("Enter a valid email address.")
        if not 10<=len(password)<=256:
            raise ValueError("Use a password between 10 and 256 characters.")
        try:
            return query("INSERT INTO users(email,password_hash,role) VALUES (%s,%s,%s)",
                         (email,generate_password_hash(password),role),True)
        except mysql.connector.IntegrityError:
            raise ValueError("Email already registered. Sign in instead.")

    @app.cli.command("create-admin")
    @click.argument("email")
    @click.password_option()
    def create_admin(email,password):
        try:
            register(email.strip().lower(),password,"admin")
        except ValueError as e:
            raise click.ClickException(str(e))
        click.echo("Administrator created.")

    def page(mode,**kwargs):
        return render_template("learner.html",mode=mode,fields=FIELDS,**kwargs)

    @app.route("/sign-in",methods=["GET","POST"])
    @app.route("/register",methods=["GET","POST"])
    def account():
        if g.user:
            return redirect("/account")
        mode=request.path[1:]
        if request.method=="POST":
            email=request.form.get("email","").strip().lower()
            password=request.form.get("password","")
            try:
                if mode=="register":
                    uid=register(email,password,"student")
                else:
                    rows=query("SELECT id,password_hash FROM users WHERE email=%s",(email,))
                    if not rows or not check_password_hash(rows[0]["password_hash"],password):
                        raise ValueError("Check your email or username and password, or create an account.")
                    uid=rows[0]["id"]
            except ValueError as e:
                return page(mode,error=str(e)),400
            draft=session.get("draft") if not g.user else None
            session.clear()
            sign_in(uid)
            if draft:
                session["draft"]=draft
                return redirect("/result")
            return redirect("/history" if request.args.get("next")=="history" else "/")
        return page(mode)

    @app.route("/account",methods=["GET","POST"])
    def settings():
        if not g.user:
            return redirect("/sign-in")
        if request.method=="GET":
            return page("account", changed=request.args.get("changed")=="1")
        uid=g.user["id"]
        old=query("SELECT password_hash FROM users WHERE id=%s",(uid,))[0]["password_hash"]
        current=request.form.get("current","")
        new=request.form.get("password","")
        if not check_password_hash(old,current):
            return page("account",error="Check your current password and try again."),400
        if not 10<=len(new)<=256 or new==current:
            return page("account",error="Choose a different password with 10 to 256 characters."),400
        if new!=request.form.get("confirm"):
            return page("account",error="The two new passwords must match."),400
        query("UPDATE users SET password_hash=%s WHERE id=%s",(generate_password_hash(new),uid),True)
        sign_in(uid)
        return redirect("/account?changed=1")

    @app.post("/sign-out")
    def logout():
        session.clear()
        return redirect("/")

    @app.route("/assessment",methods=["GET","POST"])
    def assess():
        if request.method=="POST":
            try:
                a=answers(request.form)
            except ValueError as e:
                return page("assessment",error=str(e),values=request.form),400
            rows=query("SELECT id FROM runs ORDER BY id DESC LIMIT 1")
            if not rows:
                return page("assessment",error="No model yet. Ask the administrator to train one first.",values=request.form)
            session["draft"]=[rows[0]["id"],a]
            return redirect("/result")
        return page("assessment",values=session.get("draft",[None,{}])[1])

    @app.post("/clear")
    def clear():
        session.pop("draft",None)
        return redirect("/assessment")

    @app.get("/history")
    def saved():
        if not g.user:
            return redirect("/sign-in?next=history")
        rows=query("SELECT id,course_period,run_id,created_at,report FROM assessments WHERE user_id=%s ORDER BY id DESC",(g.user["id"],))
        for row in rows:
            row["report"]=json.loads(row["report"])
        comparison=None
        error=None
        if "first" in request.args or "second" in request.args:
            lookup={str(row["id"]):row for row in rows}
            first,second=(lookup.get(request.args.get(k)) for k in ("first","second"))
            if not first or not second or first==second:
                error="Select two different saved assessments from your history."
            else:
                comparison=(first,second)
        return page("history",history=rows,comparison=comparison,error=error)

    @app.route("/result",methods=["GET","POST"])
    @app.get("/history/<int:record>")
    def result(record=None):
        if record is not None:
            if not g.user:
                return redirect("/sign-in")
            rows=query("SELECT run_id,answers,report,created_at FROM assessments WHERE id=%s AND user_id=%s",(record,g.user["id"]))
            if not rows:
                abort(404)
            row=rows[0]
            rid,a,report=row["run_id"],json.loads(row["answers"]),json.loads(row["report"])
        else:
            if "draft" not in session:
                return redirect("/assessment")
            rid,a=session["draft"]
            row=query("SELECT algorithm,results FROM runs WHERE id=%s",(rid,))[0]
            report=profile(a,dict(json.loads(row["results"]),algorithm=row["algorithm"]))
            if request.method=="POST":
                if not g.user:
                    return redirect("/sign-in")
                saved_id=query("INSERT INTO assessments(user_id,run_id,course_period,answers,report) VALUES (%s,%s,%s,%s,%s)",
                               (g.user["id"],rid,a["period"],json.dumps(a),json.dumps(report)),True)
                session.pop("draft")
                return redirect(f"/history/{saved_id}")
        download="download" in request.args
        html=page("report",saved_at=row["created_at"] if record else None,a=a,r=report,rid=rid,record=record,download=download)
        if download:
            return Response(html,mimetype="text/html",headers={"Content-Disposition":f"attachment; filename=CourseLens-run{rid}-{record or 'preview'}.html"})
        return html

