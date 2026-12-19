import os
import secrets
from pathlib import Path
import mysql.connector

key = Path(os.environ["LOCALAPPDATA"]) / "IT14Analytics" / "db.key"
key.parent.mkdir(exist_ok=True)
if not key.exists():
    with key.open("x") as f:
        f.write(secrets.token_hex(32))

with mysql.connector.connect(host="127.0.0.1", user="root",
                             password=os.getenv("IT14_ADMIN_PASSWORD", "")) as db:
    with db.cursor() as cur:
        schema = Path(__file__).with_name("it14_analytics.sql").read_text(encoding="utf-8-sig")
        for statement in schema.split(";"):
            if statement.strip():
                cur.execute(statement)
        cur.execute("SHOW COLUMNS FROM runs LIKE 'archived'")
        if not cur.fetchall():
            cur.execute("ALTER TABLE runs ADD COLUMN archived BOOLEAN NOT NULL DEFAULT FALSE")
        cur.execute("CREATE USER IF NOT EXISTS 'it14_backend'@'localhost' IDENTIFIED BY %s",
                    (key.read_text(),))
        cur.execute("GRANT SELECT, INSERT ON it14_analytics.* TO 'it14_backend'@'localhost'")
        cur.execute("GRANT UPDATE (password_hash) ON it14_analytics.users TO 'it14_backend'@'localhost'")
print("Database ready")
