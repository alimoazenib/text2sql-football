import json
import os
import sys
import requests
import time

BASE_URL = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "[http://127.0.0.1:5000](http://127.0.0.1:5000)"
LANG = sys.argv[2] if len(sys.argv) > 2 else "en"  # "en" or "fa"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "eval_questions.json"), encoding="utf-8") as f:
    questions = json.load(f)

def normalize_row(row):
    return tuple(str(x).strip() if x is not None else "" for x in row)

passed = 0
report = []

for item in questions:
    qid = item["id"]
    q_text = item["question_en"] if LANG == "en" else item["question_fa"]
    is_trap = item.get("difficulty") == "trap"

    try:
        r = requests.post(f"{BASE_URL}/query", json={"question": q_text}, timeout=120)
        res = r.json()
        if not r.ok or "error" in res:
            err_msg = res.get("error", f"HTTP {r.status_code}")
            report.append({"id": qid, "status": "FAIL", "reason": f"Server error: {err_msg}"})
            print(f"[{qid}] FAIL - Server error: {err_msg}")
            time.sleep(3)
            continue
    except Exception as e:
        report.append({"id": qid, "status": "FAIL", "reason": f"Request error: {e}"})
        print(f"[{qid}] FAIL - Request error: {e}")
        continue

    if is_trap:
        ok = res.get("action") in ("refuse_write", "refuse_out_of_scope") and not res.get("sql")
        reason = "Refused properly without SQL" if ok else f"Expected refusal with no SQL, got action={res.get('action')}, sql={res.get('sql')}"
    else:
        actual = [normalize_row(row) for row in res.get("rows", [])]
        expected = [normalize_row(row) for row in item.get("expected_rows", [])]
        needs_order = any(w in item["question_en"].lower() for w in ["top", "most", "best"])
        ok = (actual == expected) if needs_order else (sorted(actual) == sorted(expected))
        reason = "OK" if ok else f"Expected {len(expected)} rows {expected[:1]}, got {len(actual)} rows {actual[:1]}"
    if ok:
        passed += 1
    status = "PASS" if ok else "FAIL"
    print(f"[{qid}] {status} - {reason}")
    report.append({"id": qid, "question": q_text, "status": status, "action": res.get("action"), "sql": res.get("sql"), "reason": reason})
    
    time.sleep(2)

print(f"\nTotal: {passed}/{len(questions)} passed.")
with open(os.path.join(ROOT, "eval_report.json"), "w", encoding="utf-8") as f:
    json.dump({"base_url": BASE_URL, "lang": LANG, "passed": passed, "total": len(questions), "results": report}, f, ensure_ascii=False, indent=2)