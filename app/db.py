import os
import re
import sqlite3
import time

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE_DIR, "football.db"))
ROW_LIMIT = int(os.environ.get("ROW_LIMIT", "200"))
TIME_LIMIT_MS = int(os.environ.get("TIME_LIMIT_MS", "5000"))

FORBIDDEN = [
    "insert", "update", "delete", "drop", "alter", "create", "attach",
    "detach", "pragma", "replace", "truncate", "grant", "revoke",
    "vacuum", "reindex",
]

def _strip_comments(sql: str) -> str:
    s = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    s = re.sub(r"--[^\n]*", " ", s)
    return s.strip()

def get_conn():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(f"Database not found at: {DB_PATH}")
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True, timeout=5)

def validate_sql(sql):
    if not sql or not isinstance(sql, str):
        return False, "هیچ کوئری SQL تولید نشد.", None

    cleaned = _strip_comments(sql)
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].rstrip()
    if ";" in cleaned:
        return False, "بیش از یک دستور SQL مجاز نیست.", None

    low = cleaned.lower()
    if not (low.startswith("select") or low.startswith("with")):
        return False, "فقط دستورات SELECT یا WITH ... SELECT مجاز هستند.", None

    for kw in FORBIDDEN:
        if re.search(r"\b" + kw + r"\b", low):
            return False, f"کلمه کلیدی غیرمجاز شناسایی شد: {kw.upper()}", None

    try:
        conn = get_conn()
        cur = conn.execute("EXPLAIN QUERY PLAN " + cleaned)
        plan_rows = [dict(id=r[0], parent=r[1], detail=r[3]) for r in cur.fetchall()]
        conn.close()
    except Exception as e:
        return False, f"خطا در بررسی ساختار (Dry-run): {e}", None

    return True, "کوئری معتبر و فقط‌خواندنی است.", plan_rows

def run_sql(sql):
    cleaned = _strip_comments(sql)
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].rstrip()

    conn = get_conn()
    start = time.time()

    def progress_handler():
        if (time.time() - start) * 1000 > TIME_LIMIT_MS:
            return 1
        return 0

    conn.set_progress_handler(progress_handler, 1000)
    try:
        cur = conn.execute(cleaned)
        rows = cur.fetchmany(ROW_LIMIT + 1)
        truncated = len(rows) > ROW_LIMIT
        rows = rows[:ROW_LIMIT]
        cols = [d[0] for d in cur.description] if cur.description else []
    except sqlite3.OperationalError as e:
        if "interrupted" in str(e).lower():
            raise TimeoutError("زمان اجرای کوئری از حد مجاز فراتر رفت.")
        raise
    finally:
        conn.close()

    elapsed_ms = round((time.time() - start) * 1000, 1)
    return cols, rows, truncated, elapsed_ms

def extract_tables_from_sql(sql):
    if not sql:
        return []
    conn = get_conn()
    cur = conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")
    valid_objects = {r[0].lower(): r[0] for r in cur.fetchall()}
    conn.close()

    found = []
    for tok in re.findall(r"\b[a-zA-Z_][a-zA-Z0-9_]*\b", sql):
        low = tok.lower()
        if low in valid_objects and valid_objects[low] not in found:
            found.append(valid_objects[low])
    return found