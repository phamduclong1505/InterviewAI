"""Tạo repo_stats.db mẫu cho agent Text-to-SQL."""
import os
import random
import sqlite3

DB = os.path.join(os.path.dirname(__file__), "..", "repo_stats.db")
REPOS = [
    ("fastapi/fastapi", "Python", 80000, 6800, 150, "web"),
    ("nestjs/nest", "TypeScript", 69000, 7600, 60, "web"),
    ("langchain-ai/langchain", "Python", 98000, 16000, 400, "llm"),
    ("langchain-ai/langgraph", "Python", 12000, 2000, 120, "llm"),
    ("pallets/flask", "Python", 68000, 16000, 10, "web"),
    ("expressjs/express", "JavaScript", 65000, 16000, 120, "web"),
    ("django/django", "Python", 81000, 32000, 0, "web"),
    ("vercel/next.js", "JavaScript", 127000, 27000, 2900, "web"),
]
LABELS = ["bug", "feature", "docs", "question", "auth"]

if os.path.exists(DB):
    os.remove(DB)
con = sqlite3.connect(DB)
con.executescript("""
CREATE TABLE repos(id INTEGER PRIMARY KEY, full_name TEXT, language TEXT, stars INTEGER, forks INTEGER,
                   open_issues INTEGER, created_at TEXT, topic TEXT);
CREATE TABLE issues(id INTEGER PRIMARY KEY, repo_id INTEGER REFERENCES repos(id), title TEXT, state TEXT,
                    label TEXT, created_at TEXT, closed_at TEXT);
""")
random.seed(42)
for i, (name, lang, stars, forks, oi, topic) in enumerate(REPOS, 1):
    con.execute("INSERT INTO repos VALUES (?,?,?,?,?,?,?,?)",
                (i, name, lang, stars, forks, oi, f"20{random.randint(10, 20)}-01-01", topic))
    for j in range(40):
        closed = random.random() < 0.7
        m = random.randint(1, 12)
        con.execute("INSERT INTO issues(repo_id,title,state,label,created_at,closed_at) VALUES (?,?,?,?,?,?)",
                    (i, f"Issue {j} of {name}", "closed" if closed else "open", random.choice(LABELS),
                     f"2025-{m:02d}-01", f"2025-{m:02d}-15" if closed else None))
con.commit()
print("Seeded", DB)
