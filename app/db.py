import os
import re
import sqlite3
import time

DB_PATH = os.environ.get("DB_PATH", "football.db")
ROW_LIMIT = int(os.environ.get("ROW_LIMIT", "200"))
TIME_LIMIT_MS = int(os.environ.get("TIME_LIMIT_MS", "5000"))

FORBIDDEN = [
    "insert", "update", "delete", "drop", "alter", "create", "attach",
    "detach", "pragma", "replace", "truncate", "grant", "revoke",
    "vacuum", "reindex",
]

def get_conn():
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True, timeout=5)

def validate_sql(sql):
    if not sql or not isinstance(sql, str):
        return False, "no sql provided"
    s = sql.strip()
    # remove trailing semicolon
    if s.endswith(";"):
        s = s[:-1].rstrip()
    if ";" in s:
        return False, "more than one statement"
    low = s.lower()
    # must start with select or with
    if not (low.startswith("select") or low.startswith("with")):
        return False, "must be a SELECT or WITH ... SELECT"
    for kw in FORBIDDEN:
        if re.search(r"\b" + kw + r"\b", low):
            return False, f"forbidden keyword: {kw}"
    # check tables/columns exist
    try:
        conn = get_conn()
        cur = conn.execute("EXPLAIN QUERY PLAN " + s)
        cur.fetchall()
        conn.close()
    except Exception as e:
        return False, f"dry-run failed: {e}"
    return True, "ok"

def run_sql(sql):
    s = sql.strip()
    if s.endswith(";"):
        s = s[:-1].rstrip()
    conn = get_conn()
    conn.execute(f"PRAGMA busy_timeout = {TIME_LIMIT_MS}")
    start = time.time()
    cur = conn.execute(s)
    rows = cur.fetchmany(ROW_LIMIT + 1)
    truncated = len(rows) > ROW_LIMIT
    rows = rows[:ROW_LIMIT]
    cols = [d[0] for d in cur.description] if cur.description else []
    conn.close()
    elapsed = (time.time() - start) * 1000
    if elapsed > TIME_LIMIT_MS:
        raise TimeoutError("query too slow")
    return cols, rows, truncated

def schema_tables():
    conn = get_conn()
    cur = conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names
