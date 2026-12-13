import os
import random
import sqlite3
import time
import urllib.request
from datetime import datetime, timezone

DB_PATH = "/data/jobs.db"
CHECK_URL = os.environ.get("CHECK_URL", "https://example.com")
INTERVAL = 60  # seconds


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ran_at TEXT NOT NULL,
            random_number INTEGER NOT NULL,
            url TEXT NOT NULL,
            status TEXT NOT NULL
        )
    """)
    conn.commit()
    return conn


def check(url):
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            return str(resp.status)
    except Exception as exc:  # offline is fine, just record it
        return f"error: {type(exc).__name__}"


def run_once(conn):
    row = (
        datetime.now(timezone.utc).isoformat(timespec="seconds"),
        random.randint(1, 100),
        CHECK_URL,
        check(CHECK_URL),
    )
    conn.execute(
        "INSERT INTO runs (ran_at, random_number, url, status) VALUES (?, ?, ?, ?)",
        row,
    )
    conn.commit()
    print("saved:", row, flush=True)


if __name__ == "__main__":
    conn = init_db()
    while True:
        started = time.time()
        run_once(conn)
        time.sleep(max(0, INTERVAL - (time.time() - started)))
