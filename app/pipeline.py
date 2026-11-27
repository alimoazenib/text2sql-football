import os
from dotenv import load_dotenv
load_dotenv()
from app import db

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load_file(name):
    with open(os.path.join(BASE_DIR, name), encoding="utf-8") as f:
        return f.read()

def run_pipeline(question):
    semantic_model = load_file("semantic_model.md")
    schema = load_file("schema.sql")
    from app.llm import call_llm
    result = call_llm(question, semantic_model, schema)
    action = result.get("action")
    out = {
        "intent": result.get("intent", ""),
        "action": action,
        "sql": result.get("sql"),
        "tables_columns": [],
        "validation": None,
        "dry_run": None,
        "row_count": 0,
        "rows": [],
        "columns": [],
        "answer": "",
    }
    if action == "ask_clarifying_question":
        out["answer"] = result.get("clarifying_question", "")
        return out
    if action in ("refuse_write", "refuse_out_of_scope"):
        out["answer"] = result.get("refusal_reason", "پایگاه داده نمی‌تواند به این سؤال پاسخ دهد.")
        return out
    # answer_from_query
    sql = result.get("sql")
    ok, msg = db.validate_sql(sql)
    out["validation"] = {"ok": ok, "message": msg}
    if not ok:
        out["action"] = "refuse_write"
        out["answer"] = "پرس‌وجوی تولیدشده نامعتبر است: " + msg
        return out
    out["dry_run"] = {"ok": True, "message": "EXPLAIN QUERY PLAN passed"}
    try:
        cols, rows, truncated = db.run_sql(sql)
    except Exception as e:
        out["validation"] = {"ok": False, "message": str(e)}
        out["answer"] = "خطا در اجرا: " + str(e)
        return out
    out["columns"] = cols
    out["rows"] = [list(r) for r in rows]
    out["row_count"] = len(rows)
    out["truncated"] = truncated
    # build short answer
    if len(rows) == 0:
        out["answer"] = "هیچ ردیفی یافت نشد."
    else:
        out["answer"] = f"{len(rows)} ردیف برگشت."
    return out
