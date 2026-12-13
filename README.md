# Python job that runs every minute (Docker)

[← Back to all guides: It Works On My Container](https://github.com/7thQuark/it-works-on-my-container)

Build a container that runs a Python script every minute. Each run records the time, a random number and the status of a URL, and saves a row to a SQLite file on your machine. No cron, no packages, no published ports.

**You'll end up with:**

```
python-cron-job/
├── job.py               # the loop: runs once a minute, saves a row
├── show.py              # prints the latest rows
├── Dockerfile           # how to build the image
├── docker-compose.yml   # runs the job, mounts ./data
├── .env                 # settings (optional)
├── data/                # created for you: holds jobs.db
└── .gitignore
```

## 1. Make the project folder

```bash
mkdir python-cron-job && cd python-cron-job
```

## 2. The job

Creates a `runs` table, then loops forever: check the URL, save a row, sleep until the next minute. If you're offline it saves `error: ...` as the status instead of crashing.

Copy into **`job.py`**:

```python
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
```

## 3. The viewer

Prints the last 10 rows.

Copy into **`show.py`**:

```python
import sqlite3

conn = sqlite3.connect("/data/jobs.db")
rows = conn.execute(
    "SELECT id, ran_at, random_number, url, status FROM runs ORDER BY id DESC LIMIT 10"
).fetchall()
for row in reversed(rows):
    print(row)
print(f"{len(rows)} row(s) shown")
```

## 4. The Dockerfile

Only the standard library is used, so there is nothing to install.

Copy into **`Dockerfile`**:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY job.py show.py ./
CMD ["python", "-u", "job.py"]
```

## 5. Docker Compose

`./data` on your machine is mounted at `/data` in the container, so the database survives restarts.

Copy into **`docker-compose.yml`**:

```yaml
services:
  job:
    build: .
    environment:
      CHECK_URL: ${CHECK_URL:-https://example.com}
    volumes:
      - ./data:/data   # the SQLite file lives here on your machine
    restart: unless-stopped
```

## 6. Settings

Optional: change which URL is checked. Copy into **``.env``**:

```
CHECK_URL=https://example.com
```

Keep it and the data out of git. Copy into **`.gitignore`**:

```
.env
data/
__pycache__/
```

> This repo ships `.env.example`. Start with `cp .env.example .env`.

## 7. Run it

```bash
docker compose up --build -d
docker compose logs -f job      # Ctrl+C to stop watching
```

## 8. Try it

Wait about 70 seconds, then:

```bash
docker compose exec job python show.py
```

You should see two or more rows like `(1, '2026-01-01T12:00:00+00:00', 42, 'https://example.com', '200')`. The file is also on your machine at `data/jobs.db`.

## Stop and clean up

| Command | Does |
|---|---|
| `docker compose down` | Stop and remove the container (`data/` kept) |
| `rm -rf data` | Delete the saved rows |
