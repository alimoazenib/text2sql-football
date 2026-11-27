import os
import json
import requests

API_KEY = os.environ.get("API_KEY") or os.environ.get("OPENAI_API_KEY", "")
BASE_URL = os.environ.get("BASE_URL", "https://api.openai.com/v1").rstrip("/")
MODEL = os.environ.get("MODEL", "gpt-4o-mini")

SYSTEM_PROMPT = """You are a Text-to-SQL assistant for a football database (Iran Persian Gulf Pro League 2026-27).
You must output ONLY a JSON object with keys:
- action: one of "answer_from_query", "ask_clarifying_question", "refuse_write", "refuse_out_of_scope"
- sql: a single read-only SELECT or WITH...SELECT statement, or null
- intent: short description of what the user wants
- clarifying_question: (only if ask_clarifying_question) one follow-up question in Persian
- refusal_reason: (only if refuse) reason in Persian

Rules:
- Never write to the database. Refuse writes with refuse_write.
- If the question cannot be answered from the schema (e.g. fans, transfers, other seasons), use refuse_out_of_scope.
- If ambiguous (e.g. "best player"), ask one clarifying question; do not choose a meaning.
- A team plays home OR away. Use v_team_match or UNION/OR for team queries.
- Scorer's club = goal.scorer_team_id, not goal.team_id. Exclude own goals for scorer charts.
- Referee and stadium live on match.
- Played matches = status='finished'. Standings also count 'awarded'.
- Sending-off = card_type IN ('red','second_yellow').
- Read semantic_model.md rules (provided).
- Return only JSON, no markdown.
"""

def call_llm(question, semantic_model, schema):
    if not API_KEY:
        raise RuntimeError("API_KEY not set")
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"SEMANTIC MODEL:\n{semantic_model}\n\nSCHEMA:\n{schema}\n\nQUESTION: {question}\n\nReturn JSON only."},
    ]
    r = requests.post(
        f"{BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json={"model": MODEL, "messages": messages, "temperature": 0.1},
        timeout=60,
    )
    r.raise_for_status()
    content = r.json()["choices"][0]["message"]["content"].strip()
    # strip code fences if present
    if content.startswith("```"):
        content = content.strip("`").strip()
        if content.lower().startswith("json"):
            content = content[4:].strip()
    return json.loads(content)
