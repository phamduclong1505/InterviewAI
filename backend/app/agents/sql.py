"""Text-to-SQL trên dữ liệu thống kê repo (SQLite, read-only), chỉ cho phép SELECT."""
import asyncio
import re
import sqlite3
from pydantic import BaseModel
from .. import config
from ..llm import get_llm, text_of

SCHEMA = """
repos(id INTEGER, full_name TEXT, language TEXT, stars INTEGER, forks INTEGER,
      open_issues INTEGER, created_at TEXT, topic TEXT)
issues(id INTEGER, repo_id INTEGER REFERENCES repos(id), title TEXT, state TEXT,
       label TEXT, created_at TEXT, closed_at TEXT)
"""


class SQLQuery(BaseModel):
    sql: str


def _is_safe(sql: str) -> bool:
    return bool(re.match(r"(?is)^\s*(select|with)\b", sql)) and ";" not in sql


def _run(sql: str):
    con = sqlite3.connect(f"file:{config.SQL_DB_PATH}?mode=ro", uri=True)
    try:
        cur = con.execute(sql)
        cols = [c[0] for c in cur.description]
        return cols, cur.fetchmany(50)
    finally:
        con.close()


async def answer_sql(task: str) -> str:
    llm = get_llm().with_structured_output(SQLQuery)
    sql = (await llm.ainvoke(f"Schema SQLite:\n{SCHEMA}\nViết MỘT câu SELECT trả lời: {task}")).sql.strip().rstrip(";")
    for attempt in range(2):
        if not _is_safe(sql):
            return f"Từ chối truy vấn không phải SELECT:\n```sql\n{sql}\n```"
        try:
            cols, rows = await asyncio.to_thread(_run, sql)
            break
        except Exception as e:
            if attempt == 1:
                return f"Lỗi SQL: {e}\n```sql\n{sql}\n```"
            sql = (await llm.ainvoke(f"Schema:\n{SCHEMA}\nSQL lỗi: {sql}\nLỗi: {e}\nSửa lại câu SELECT.")).sql.strip().rstrip(";")
    table = " | ".join(cols) + "\n" + "\n".join(" | ".join(map(str, r)) for r in rows)
    msg = await get_llm(fast=True).ainvoke(f"Câu hỏi: {task}\nKết quả:\n{table}\nTóm tắt ngắn gọn.")
    return f"{text_of(msg)}\n\n```sql\n{sql}\n```\n\n```\n{table}\n```"
