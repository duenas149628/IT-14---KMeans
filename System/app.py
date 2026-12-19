import json
import os
from pathlib import Path
from threading import Lock

import mysql.connector
from flask import Flask, request, abort
from werkzeug.utils import secure_filename

from associations import MINERS, fit_ranges, encode, mine
from clustering import LearnerClusters, load_dataset
from evaluation import evaluate

app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=4*1024*1024, TRUSTED_HOSTS=["localhost", "127.0.0.1"])
dataset = Path(__file__).resolve().parent.parent / "Dataset" / "IT14_OULAD.csv"
busy = Lock()


def query(sql, args=(), insert=False):
    key = Path(os.environ["LOCALAPPDATA"]) / "IT14Analytics" / "db.key"
    with mysql.connector.connect(host="127.0.0.1", user="it14_backend",
                                 password=key.read_text(), database="it14_analytics") as db:
        with db.cursor(dictionary=True) as cur:
            cur.execute("SET time_zone = '+00:00'")
            cur.execute(sql, args)
            if insert:
                db.commit()
                return cur.lastrowid
            return cur.fetchall()


@app.errorhandler(mysql.connector.Error)
def db_error(error):
    return {"error": "Check Laragon MySQL and run setup_db.py."}, 503


@app.get("/api/status")
def index():
    return {"service": "IT14 Learner Analytics", "database": query("SELECT DATABASE() AS name")[0]["name"],
            "runs": "/api/runs", "algorithms": list(MINERS)}


@app.get("/api/runs")
def history():
    return query("SELECT id, created_at, source, n_records, algorithm FROM runs WHERE archived=FALSE OR EXISTS (SELECT 1 FROM assessments WHERE run_id=runs.id) ORDER BY id DESC LIMIT 50")


@app.get("/api/runs/<int:run_id>")
def detail(run_id):
    rows = query("SELECT * FROM runs WHERE id=%s", (run_id,))
    if not rows:
        return {"error": "Run not found"}, 404
    row = rows[0]
    row["results"] = json.loads(row["results"])
    return row


import base64
import zlib
import numpy as np

from flask import render_template, Response
from dataset import FEATURES


@app.get("/")
def dashboard():
    return render_template("dashboard.html")


@app.get("/plotly.js")
def charts():
    from plotly.offline import get_plotlyjs
    return Response(get_plotlyjs(), mimetype="application/javascript",
                    headers={"Cache-Control": "private, max-age=86400"})


def dashboard_rows(row):
    r = row["results"]
    if "snapshot" in r:
        x = np.array(json.loads(zlib.decompress(base64.b64decode(r.pop("snapshot")))))
    else:
        if row["source"] != dataset.name:
            raise ValueError("Train this CSV again to enable filters.")
        x = load_dataset(dataset).to_numpy()
    if len(x) != row["n_records"] or not np.allclose(x.mean(axis=0), r["mean"]):
        raise ValueError("The dataset changed. Train a new model.")
    pc = ((x - r["mean"]) / r["scale"] - r["offset"]) @ np.array(r["axes"]).T
    labels = np.argmin(np.linalg.norm(pc[:, None] - r["centers"], axis=2), axis=1) + 1
    for group in r["profiles"]["PCA-5"]:
        subset = x[labels == group["group"]]
        if len(subset) != group["enrollments"] or not np.allclose(
                subset.mean(axis=0), [group[f] for f in FEATURES]):
            raise ValueError("Group totals differ from training. Please retrain.")
    xy = np.zeros((len(x), 2))
    xy[:, :min(2, pc.shape[1])] = pc[:, :2]
    return np.column_stack([x, labels, xy.round(4)]).tolist()


@app.get("/api/dashboard/<int:run_id>")
def dashboard_data(run_id):
    row = detail(run_id)
    if isinstance(row, tuple):
        return row
    try:
        row["points"] = dashboard_rows(row)
        import pandas as pd
        x = pd.DataFrame(row["points"]).iloc[:, :6]
        row["results"]["correlation"] = json.loads(x.corr().to_json(orient="values"))
        row["results"]["distribution"] = records(x.describe().T)
        for profile in row["results"]["profiles"]["PCA-5"]:
            profile["name"], profile["description"] = group_description([profile[k] for k in FEATURES])
    except (ValueError, FileNotFoundError) as error:
        return {"error": str(error)}, 409
    return row


@app.errorhandler(413)
def too_large(error):
    return {"error": "Upload a CSV smaller than 4 MiB."}, 413


def records(frame):
    return json.loads(frame.to_json(orient="records"))


stage = (0, "Checking CSV columns and values")


def report(step, message):
    global stage
    stage = (step, message)


@app.get("/api/training-progress")
def training_progress():
    step, message = stage
    return {"active": busy.locked(), "step": step, "message": message}


def analyze(data, algorithm, progress=lambda *_: None):
    progress(1, "Scaling data, applying PCA and fitting K-Means")
    run = LearnerClusters(data)
    p = run.preprocessing
    ranges = fit_ranges(data)
    progress(2, f"Finding behavior patterns with {algorithm}")
    items, rules, seconds = mine(encode(data, ranges), algorithm)
    return dict(snapshot=base64.b64encode(zlib.compress(json.dumps(data.to_numpy().tolist()).encode())).decode(), evaluation=records(evaluate(run, progress)), retained=p.retained,
                variance=records(p.variance.reset_index()), loadings=json.loads(p.loadings.to_json()),
                profiles={f"{v}-{k}": records(df.reset_index()) for (v,k), df in run.profiles.items()},
                features=list(data.columns), defaults={"view":"PCA","k":5,"seed":42,"n_init":10},
                scale=p.scaler.scale_.tolist(), mean=p.scaler.mean_.tolist(),
                axes=p.pca.components_[:p.retained].tolist(), offset=p.pca.mean_.tolist(),
                centers=run.models["PCA",5].cluster_centers_.tolist(),
                ranges=ranges.to_dict(), rules=records(rules), itemsets=len(items),
                mining_seconds=seconds, thresholds=dict(support=.05, confidence=.6, lift=1.1))


@app.post("/api/runs")
def train():
    if request.headers.get("X-IT14") != "train":
        abort(403)
    algorithm = request.form.get("algorithm", "Apriori")
    if algorithm not in MINERS:
        return {"error": "Choose Apriori or FP-Growth."}, 400
    upload = request.files.get("file")
    source = dataset.name if upload is None else secure_filename(upload.filename or "")
    if not source.lower().endswith(".csv"):
        return {"error": "Select a CSV file."}, 400
    if not busy.acquire(False):
        return {"error": "Training is already running."}, 409
    try:
        report(0, "Checking CSV columns and values")
        data = load_dataset(dataset if upload is None else upload.stream)
        if len(data) > 40000:
            return {"error": "Local training supports up to 40,000 rows."}, 400
        results = analyze(data, algorithm, report)
        # Ensure this model can reproduce its training groups before publishing.
        dashboard_rows({"results":results.copy(), "n_records":len(data)})
        report(17, "Saving the model and results in MySQL")
        run_id = query("INSERT INTO runs(source,n_records,algorithm,results) VALUES (%s,%s,%s,%s)",
                       (source[:255], len(data), algorithm, json.dumps(results, allow_nan=False)), True)
        return {"id":run_id, "url":f"/api/runs/{run_id}"}, 201
    except FileNotFoundError:
        return {"error": "Default dataset missing. Restore Dataset/IT14_OULAD.csv or select Upload CSV."}, 400
    except UnicodeDecodeError:
        return {"error": "Save the file as UTF-8 CSV and upload it again."}, 400
    except ValueError as error:
        return {"error": str(error) + " Check the CSV headers and values, then retry."}, 400
    finally:
        busy.release()


from learner import install, group_description
install(app, lambda *args: query(*args))

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5014)

