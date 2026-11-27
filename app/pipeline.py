import os
from dotenv import load_dotenv
load_dotenv()

from app import db
from app.llm import call_llm, generate_answer

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load_file(name):
    with open(os.path.join(BASE_DIR, name), encoding="utf-8") as f:
        return f.read()

def run_pipeline(question, context=None):
    semantic_model = load_file("semantic_model.md")
    schema = load_file("schema.sql")

    result = call_llm(question, semantic_model, schema, context=context)
    action = result.get("action", "refuse_out_of_scope")

    out = {
        "intent": result.get("intent", ""),
        "action": action,
        "sql": result.get("sql"),
        "tables_columns": result.get("tables_columns") or [],
        "tables_used": [],
        "validation": None,
        "dry_run": None,
        "row_count": 0,
        "elapsed_ms": 0,
        "rows": [],
        "columns": [],
        "truncated": False,
        "answer": "",
    }

    if action == "ask_clarifying_question":
        out["sql"] = None
        out["answer"] = result.get("clarifying_question") or "لطفاً منظور خود را دقیق‌تر مشخص کنید."
        return out

    if action in ("refuse_write", "refuse_out_of_scope"):
        out["sql"] = None
        out["answer"] = result.get("refusal_reason") or "پایگاه داده نمی‌تواند به این سؤال پاسخ دهد."
        return out

    sql = result.get("sql")
    ok, msg, plan = db.validate_sql(sql)
    out["validation"] = {"ok": ok, "message": msg}
    out["tables_used"] = db.extract_tables_from_sql(sql)

    if not ok:
        out["action"] = "refuse_write"
        out["dry_run"] = {"ok": False, "plan": []}
        out["answer"] = f"پرس‌وجوی تولیدشده در مرحله اعتبارسنجی رد شد: {msg}"
        return out

    out["dry_run"] = {"ok": True, "plan": plan}

    try:
        cols, rows, truncated, elapsed_ms = db.run_sql(sql)
    except Exception as e:
        out["validation"] = {"ok": False, "message": str(e)}
        out["answer"] = f"خطا در اجرای کوئری: {e}"
        return out

    out["columns"] = cols
    out["rows"] = [list(r) for r in rows]
    out["row_count"] = len(rows)
    out["truncated"] = truncated
    out["elapsed_ms"] = elapsed_ms

    try:
        out["answer"] = generate_answer(question, sql, cols, out["rows"])
    except Exception:
        out["answer"] = f"{len(rows)} ردیف از پایگاه داده بازیابی شد." if rows else "هیچ ردیفی یافت نشد."

    return out