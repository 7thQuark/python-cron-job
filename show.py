import sqlite3

conn = sqlite3.connect("/data/jobs.db")
rows = conn.execute(
    "SELECT id, ran_at, random_number, url, status FROM runs ORDER BY id DESC LIMIT 10"
).fetchall()
for row in reversed(rows):
    print(row)
print(f"{len(rows)} row(s) shown")
