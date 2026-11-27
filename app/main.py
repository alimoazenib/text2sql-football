import os
from dotenv import load_dotenv
load_dotenv()
from flask import Flask, render_template, request, jsonify

app = Flask(__name__, template_folder="../templates", static_folder="../static")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/query", methods=["POST"])
def query():
    data = request.get_json(force=True)
    q = (data.get("question") or "").strip()
    if not q:
        return jsonify({"error": "empty question"}), 400
    from app.pipeline import run_pipeline
    try:
        res = run_pipeline(q)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    return jsonify(res)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=True)
