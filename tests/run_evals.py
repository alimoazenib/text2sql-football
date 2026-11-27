import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv
load_dotenv()
from app.pipeline import run_pipeline

def main():
    with open("../football_text2sql/eval_questions.json", encoding="utf-8") as f:
        # fallback path
        pass
    # try local copy
    eq_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "eval_questions.json")
    if not os.path.exists(eq_path):
        eq_path = "/home/ali/Downloads/e38e5145408f45ca9a9e7c4f89db34f2/football_text2sql/eval_questions.json"
    with open(eq_path, encoding="utf-8") as f:
        questions = json.load(f)
    results = []
    for q in questions:
        print("===", q["id"], q["question_en"])
        try:
            res = run_pipeline(q["question_en"])
        except Exception as e:
            print("ERR", e); results.append((q["id"], "ERROR", str(e))); continue
        if q.get("expected_behaviour") == "refuse_or_explain":
            ok = res["action"] in ("refuse_write", "refuse_out_of_scope", "ask_clarifying_question")
            print("trap action:", res["action"], "PASS" if ok else "FAIL")
            results.append((q["id"], "PASS" if ok else "FAIL", res["action"]))
            continue
        # compare rows
        exp_cols = q["expected_columns"]
        exp_rows = q["expected_rows"]
        got_rows = res.get("rows", [])
        # normalize: compare as lists of lists
        match = (got_rows == exp_rows)
        print("rows match:", match, "got", len(got_rows), "exp", len(exp_rows))
        results.append((q["id"], "PASS" if match else "FAIL", res.get("sql")))
    # summary
    passes = sum(1 for r in results if r[1] == "PASS")
    print("\nSUMMARY:", passes, "/", len(results))
    for r in results:
        print(r[0], r[1])

if __name__ == "__main__":
    main()
