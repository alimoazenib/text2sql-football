# Football Text-to-SQL Analytics

A bilingual (**English & Persian**) Text-to-SQL analytics engine for the **Iran Persian Gulf Pro League (Season 2026–27 / 1405–06)**. Ask natural-language questions about matches, teams, players, coaches, referees, or match events, and receive verified SQL queries, concise analytical reports, interactive charts, and full execution traces.

---

## Key Features

- **Bilingual Natural Language Interface:** Supports queries in both English and Persian with automatic language-matched analytical reports.
- **Semantic Model Grounding:** Uses an external `semantic_model.md` mapping football terminology and join rules directly to the SQLite schema.
- **Strict Read-Only Validation & Dry-Run:**
  - Enforces single `SELECT` or `WITH ... SELECT` statements only.
  - Strips SQL comments and blocks all write/DDL keywords (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `PRAGMA`, etc.).
  - Runs `EXPLAIN QUERY PLAN` as a dry-run before execution.
- **Sandboxed Execution:** Opens `football.db` strictly in read-only mode (`file:football.db?mode=ro`) with enforced row limits and query execution timeouts.
- **Controlled Agent Actions:** Routes every request to one of four explicit actions: `answer_from_query`, `ask_clarifying_question` (with follow-up context), `refuse_write`, or `refuse_out_of_scope`.
- **Full Explainability:** Displays user intent, tables/columns used, generated SQL, validation status, query plan, row count, and execution time.
- **Auto-Charting & Export:** Automatically visualizes numeric query results with Chart.js and supports one-click SQL copy and CSV download.

---

## Pipeline

```text
Question → Semantic Model → SQL Generation → Validation & Dry-Run → Read-Only Sandbox → Report + SQL + Chart
```

---

## Database Overview

`football.db` is a read-only SQLite snapshot of the Iran Persian Gulf Pro League (2026–27 / 1405–06) through matchweek 11:

- **18 teams**, **531 players**, **306 matches** (95 finished, 1 awarded, 3 cancelled, 207 scheduled)
- **Core tables:** `match`, `lineup`, `goal`, `card`, `substitution`, `penalty`, `var_decision`, `match_coach`, `team`, `player`, `coach`, `referee`, `stadium`
- **Views:** `v_standings`, `v_team_match`, `v_match`, `v_player_minutes`

---

## Quick Start

### 1. Local Setup

```bash
git clone https://github.com/alimoazenib/text2sql-football.git
cd text2sql-football
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
API_KEY=your_api_key_here
BASE_URL=https://api.openai.com/v1
MODEL=gpt-4o-mini
PORT=5000
```

Run the server:

```bash
python app/main.py
```

Open `http://127.0.0.1:5000` in your browser.

### 2. Run with Docker

```bash
docker build -t text2sql-football .
docker run -p 5000:5000 --env-file .env text2sql-football
```

---

## Evaluation

Run the 17-question evaluation suite against a live instance (local or deployed):

```bash
python tests/run_evals.py http://127.0.0.1:5000 en
```

Use `fa` instead of `en` to run the Persian evaluation set. Results are saved to `eval_report.json`.

---

## Project Structure

```text
text2sql_football/
├── app/
│   ├── main.py          # Flask web server & API routes
│   ├── pipeline.py      # End-to-end Text-to-SQL orchestration
│   ├── llm.py           # LLM SQL generation & report synthesis
│   └── db.py            # SQL validation, dry-run, and read-only execution
├── templates/
│   └── index.html       # Frontend UI & Chart.js visualization
├── static/
│   └── style.css        # Styling
├── tests/
│   └── run_evals.py     # Live evaluation runner
├── football.db          # Read-only SQLite database
├── schema.sql           # Database schema
├── semantic_model.md    # Football domain semantic mapping
├── eval_questions.json  # Evaluation benchmark
├── Dockerfile
└── requirements.txt
```