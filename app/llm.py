import os
import json
import requests

API_KEY = os.environ.get("API_KEY") or os.environ.get("OPENAI_API_KEY", "")
BASE_URL = os.environ.get("BASE_URL", "https://api.openai.com/v1").rstrip("/")
MODEL = os.environ.get("MODEL", "gpt-4o-mini")

SQL_SYSTEM_PROMPT = """You are a Text-to-SQL assistant for a football database (Iran Persian Gulf Pro League 2026-27 / 1405-06).
Output ONLY a valid JSON object with these exact keys:
- action: one of "answer_from_query", "ask_clarifying_question", "refuse_write", "refuse_out_of_scope"
- sql: a single read-only SELECT or WITH...SELECT statement formatted cleanly across multiple lines, or null
- intent: short description of what the user wants (in the user's language)
- tables_columns: list of strings like ["table.column", ...] used in the SQL (empty list if sql is null)
- clarifying_question: (only if action == "ask_clarifying_question") one concise follow-up question in the user's language
- refusal_reason: (only if action in ["refuse_write", "refuse_out_of_scope"]) concise reason in the user's language
- When combining `AND` with `OR` in a `WHERE` clause (such as checking both home/away sides of a matchup), ALWAYS wrap the `OR` condition in parentheses: `WHERE m.status = 'finished' AND ((...) OR (...))`.

Strict Rules:
- Never write to the database. Refuse any write/delete/update/drop request with action="refuse_write" and sql=null.
- If the question asks for data not in the schema (e.g. fans, transfers, market value, other seasons, club history), use action="refuse_out_of_scope" and sql=null.
- If the question is genuinely ambiguous (e.g. "Who is the best player?" without specifying goals, minutes, or clean sheets), use action="ask_clarifying_question", sql=null, and ask ONE clarifying question without choosing a meaning.
- Always select English team names (`team.name` or `v_standings.team`) in SQL results, even when the question is in Persian.
- For past match scores/results, ALWAYS filter `status = 'finished'` so scheduled/future fixtures are excluded.
- STRICTLY follow the column lists and LIMITs specified in `semantic_model.md` under "Typical output columns" (e.g. do NOT use LIMIT 1 when semantic_model.md specifies LIMIT 3, LIMIT 5, or no limit; always include the exact columns listed there in the same order).
- For rankings with ties, always add a deterministic secondary sort by the FIRST selected entity column ASC
- A team plays home OR away. Use `v_team_match` or check both `home_team_id` and `away_team_id`.
- Scorer's club = `goal.scorer_team_id`, NOT `goal.team_id`. Exclude own goals (`is_own_goal = 0`) for top scorers.
- Referee and stadium live on `match`, not on event tables.
- Played matches = `status='finished'`. Standings (`v_standings`) also count `'awarded'`.
- Sending-off = `card_type IN ('red','second_yellow')`.
- Return ONLY raw JSON, no markdown fences.
"""

ANSWER_SYSTEM_PROMPT = """You are a football analyst writing a concise, clear report for a fan or analyst based ONLY on the SQL query results provided.
Rules:
- Answer in the same language as the user's question (Persian if Persian, English if English).
- Use ONLY numbers, names, and dates present in the returned rows. NEVER invent or guess facts.
- If answering in Persian, you may write English team names naturally in Persian (e.g. Persepolis -> پرسپولیس).
- If rows are empty, state clearly that no matching records were found in the database.
- Keep it concise (2 to 4 sentences max) and easy to read.
"""

def _post_chat(messages, temperature=0.1, json_mode=False):
    if not API_KEY:
        raise RuntimeError("کلید API_KEY در فایل .env تنظیم نشده است.")
    payload = {
        "model": MODEL,
        "messages": messages,
        "temperature": temperature,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    r = requests.post(
        f"{BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json=payload,
        timeout=45,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()

def call_llm(question, semantic_model, schema, context=None):
    user_prompt = f"SEMANTIC MODEL:\n{semantic_model}\n\nSCHEMA:\n{schema}\n\n"
    if context and context.get("previous_question") and context.get("clarifying_question"):
        user_prompt += (
            f"PREVIOUS QUESTION: {context['previous_question']}\n"
            f"YOUR CLARIFYING QUESTION: {context['clarifying_question']}\n"
            f"USER FOLLOW-UP ANSWER: {question}\n\n"
            "Now combine the previous question with the user's follow-up answer and return JSON only."
        )
    else:
        user_prompt += f"QUESTION: {question}\n\nReturn JSON only."

    messages = [
        {"role": "system", "content": SQL_SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
    try:
        content = _post_chat(messages, temperature=0.0, json_mode=True)
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code == 400:
            content = _post_chat(messages, temperature=0.0, json_mode=False)
        else:
            raise

    if content.startswith("```"):
        content = content.strip("`").strip()
        if content.lower().startswith("json"):
            content = content[4:].strip()
    return json.loads(content)

def generate_answer(question, sql, columns, rows):
    if not rows:
        return "هیچ داده‌ای مطابق با پرسش شما در پایگاه داده یافت نشد."
    preview_rows = rows[:25]
    messages = [
        {"role": "system", "content": ANSWER_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Question: {question}\n"
                f"SQL: {sql}\n"
                f"Columns: {columns}\n"
                f"Total rows returned: {len(rows)}\n"
                f"Rows (up to 25): {json.dumps(preview_rows, ensure_ascii=False)}"
            ),
        },
    ]
    return _post_chat(messages, temperature=0.2, json_mode=False)