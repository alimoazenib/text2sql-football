import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from dotenv import load_dotenv
load_dotenv(os.path.join(BASE_DIR, ".env"))

from flask import Flask, render_template, request, jsonify
from app.pipeline import run_pipeline

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/health")
def health():
    return jsonify({"status": "ok"})

@app.route("/query", methods=["POST"])
def query():
    data = request.get_json(silent=True) or {}
    q = (data.get("question") or "").strip()
    context = data.get("context")
    if not q:
        return jsonify({"error": "لطفاً یک سؤال وارد کنید."}), 400
    try:
        res = run_pipeline(q, context=context)
        return jsonify(res)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)