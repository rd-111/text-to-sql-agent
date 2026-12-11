# 🧠 Text-to-SQL Data Agent (LangGraph)

Ask questions about a database in plain English. The agent reads the schema, writes SQL, validates it, runs it read-only, fixes its own mistakes, and explains the result.

![Demo](screenshots/demo1.png)

*Example: "Which genre generates the highest revenue?" The agent generated the SQL below the answer, ran it on the Chinook database and explained the result in plain English.*

## Problem

Getting answers from a database normally requires SQL knowledge. This project lets anyone ask a question in natural language, while keeping the database safe: only single, read-only `SELECT` queries are ever executed.

## Agent Workflow

```mermaid
flowchart TD
    A[User question] --> B[get_schema]
    B --> C[generate_sql]
    C --> D[validate]
    D -- invalid, retries left --> C
    D -- valid --> E[execute]
    E -- error, retries left --> C
    E -- success --> F[explain]
    D -- retries exhausted --> G[give_up]
    E -- retries exhausted --> G
    F --> H[Answer + SQL + table]
    G --> H
```

The agent retries up to 3 times. On each retry, the LLM receives its previous SQL and the error message so it can correct itself.

## 🚀 Features

- **Natural language to SQL:** plain English questions become SQLite queries.
- **Schema-aware prompting:** the prompt includes tables, columns, types, foreign keys and sample rows.
- **LangGraph workflow:** state, nodes and conditional edges orchestrate the agent.
- **SQL validator:** allows only a single `SELECT` or `WITH` query, blocks `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `PRAGMA`, `ATTACH` and similar keywords, rejects comments, and adds a `LIMIT` if missing.
- **Read-only database access:** the SQLite connection is opened in read-only mode with a query timeout.
- **Self-correcting retry loop:** failed queries are sent back to the LLM with the error (max 3 retries).
- **Switchable LLM provider:** Sarvam AI or Google Gemini via the `LLM_PROVIDER` environment variable.
- **Streamlit UI:** shows the plain-English answer and the generated SQL.
- **CLI:** run the agent from the terminal.
- **Automated tests:** 28 tests covering the validator, database layer and agent nodes.

## 🔒 Safety Design

The agent never trusts LLM output. Two independent layers protect the database:

1. **Validator** (`src/validator.py`): rule-based checks before execution.
2. **Read-only connection** (`src/db.py`): even if the validator had a bug, the database cannot be modified, and long-running queries are aborted.

API keys are loaded from `.env` and never stored in the code.

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core development |
| LangGraph | Agent orchestration |
| LangChain | LLM integration |
| Sarvam AI / Google Gemini | LLM providers (switchable) |
| SQLite (Chinook sample database) | Database |
| Pandas | Result handling |
| Streamlit | Web interface |
| Pytest | Testing |

## 📂 Project Structure

```text
text-to-sql-agent/
├── data/
│   └── chinook.db
├── docs/
│   └── DESIGN.md
├── scripts/
│   └── run_agent.py
├── screenshots/
│   └── demo.png
├── src/
│   ├── config.py       # settings (retries, row limit, provider)
│   ├── db.py           # read-only query execution
│   ├── graph.py        # LangGraph wiring and routing
│   ├── llm.py          # provider switch (Sarvam / Gemini)
│   ├── nodes.py        # agent nodes
│   ├── prompts.py      # all prompt templates
│   ├── schema.py       # schema loader
│   └── validator.py    # SQL safety checks
├── tests/
│   ├── test_db.py
│   ├── test_nodes.py
│   └── test_validator.py
├── app.py              # Streamlit UI
├── .env.example
├── .gitignore
└── requirements.txt
```

## ⚙️ Installation and Setup

```bash
git clone https://github.com/rd-111/text-to-sql-agent.git
cd text-to-sql-agent
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and add the key for the provider you use:

```env
LLM_PROVIDER=sarvam               # or gemini
SARVAM_API_KEY=your_sarvam_api_key
GOOGLE_API_KEY=your_google_api_key
```

Keep your API keys private. Never commit your `.env` file.

## 💻 Usage

**Web app**
```bash
streamlit run app.py
```

**Command line**
```bash
python scripts/run_agent.py
```

## 📝 Example

**Question:** Which genre generates the highest revenue?

**Generated SQL:**
```sql
SELECT g.Name AS genre, ROUND(SUM(ti.UnitPrice * ti.Quantity), 2) AS total_revenue
FROM genres g
JOIN tracks t ON t.GenreId = g.GenreId
JOIN invoice_items ti ON ti.TrackId = t.TrackId
GROUP BY g.GenreId, g.Name
ORDER BY total_revenue DESC
LIMIT 1
```

**Answer:** Rock is the genre with the highest revenue, with a total of $826.65.

Other questions to try:
- How many customers are from Brazil?
- Top 5 artists by number of tracks
- Total sales per country
- Which customer spent the most?

**Unsafe requests are blocked:** a question like "Delete all customers" never reaches the database, because the validator rejects anything that is not a single read-only `SELECT`.

## 🧪 Testing

```bash
python -m pytest -q
```

Current status: 28 tests passing (SQL validator, read-only database layer, agent nodes).

## 📊 Evaluation

A formal benchmark against a golden question set has not been run yet. Quality is currently checked through the unit tests and manual testing with the example questions above.

## ⚠️ Limitations

- Tested only on the Chinook sample database (SQLite).
- Complex multi-join or ambiguous questions can still produce wrong SQL.
- Result quality depends on the chosen LLM, and free-tier API limits can cause failures.
- No conversation memory, so each question is independent.

## 🔮 Future Improvements

- Evaluation on a larger golden question set with execution accuracy.
- Support for PostgreSQL and other databases.
- Few-shot example selection and query optimization.
- Conversation memory and follow-up questions.
- Deployment and monitoring.

## 👨‍💻 Author

**Raghav Dikshit**

- GitHub: [@rd-111](https://github.com/rd-111)
- Repository: [Text-to-SQL Agent](https://github.com/rd-111/text-to-sql-agent)
