docs/DESIGN.md
1. Goal

A user asks a business question in English. An agent reads the schema, writes SQLite, validates it, runs it read-only, fixes its own errors, and explains the result.

Functional: schema-aware SQL generation, safety validation, a retry loop, answer plus SQL plus table.
Non-functional: read-only DB, bounded retries, row limit, 5-second timeout, visible trace, no keys in code.

2. Architecture
Streamlit UI (app.py)
   │ question
   ▼
LangGraph (src/graph.py)
START → get_schema → [classify]* → generate_sql → validate → execute → explain → END
                                        ▲             │ error     │ error
                                        └─────────────┴───────────┘  (retries < 3)
                                                      │ retries ≥ 3
                                                      ▼
                                                   give_up → END
* classify is a [PLUS] node: off-topic questions skip straight to END with a polite reply.

SQLite (mode=ro)  ◄── src/db.py          LLM (Sarvam/Gemini) ◄── src/llm.py
3. State
python
class AgentState(TypedDict):
    question: str
    schema: str
    intent: str            # "data" or "off_topic" ([PLUS])
    sql: str
    columns: list[str]
    rows: list[tuple]
    error: str | None
    retries: int
    answer: str
    trace: list[str]
4. Modules
File	Responsibility
config.py	DB path, MAX_RETRIES=3, ROW_LIMIT=100, EXPLAIN_ROWS=20, provider settings
llm.py	get_llm(), llm_text(prompt) (strips <think> blocks, safe errors)
schema.py	get_schema() (tables, types, PKs, FKs, 2 sample rows), get_table_names()
validator.py	validate_sql() safety rules
db.py	run_query() read-only with timeout
prompts.py	every prompt string
nodes.py	node functions plus error-hint helper
graph.py	wiring, routing, run_agent(), export_mermaid()
5. Nodes
Node	Reads	Writes	Logic
get_schema	none	schema	Cached schema text
classify [PLUS]	question	intent	LLM answers DATA or OFF_TOPIC
generate_sql	question, schema, error, sql	sql	Fill prompt, add few-shot examples, add retry block with an error hint if retrying, extract the SQL
validate	sql	sql, error, retries	Rule-based checks. On failure set error and increment retries
execute	sql	columns, rows, error, retries	Run read-only. On exception set error and increment retries
explain	question, sql, rows	answer	Empty result gives a fixed message with no LLM call. Otherwise the LLM sees the first 20 rows
give_up	error	answer	Friendly message plus the last error
6. Routing
python
def after_validate(s):
    if s["error"]:
        return "generate_sql" if s["retries"] < MAX_RETRIES else "give_up"
    return "execute"

def after_execute(s):
    if s["error"]:
        return "generate_sql" if s["retries"] < MAX_RETRIES else "give_up"
    return "explain"

An empty result is not an error, so it goes straight to explain.

7. Validator rules
Strip whitespace, code fences and one trailing ;
Must start with SELECT or WITH
No remaining ;, so only one statement is allowed
Block whole-word keywords outside string literals: INSERT UPDATE DELETE DROP ALTER CREATE REPLACE ATTACH DETACH PRAGMA VACUUM TRUNCATE
Reject comments (--, /*)
Append LIMIT 100 if there is none

Defence in depth: the connection uses mode=ro and a 5-second progress-handler timeout, so a validator bug still can't modify data.

8. Chinook schema (sqlitetutorial version)
Table	Key columns
artists	ArtistId, Name
albums	AlbumId, Title, ArtistId
tracks	TrackId, Name, AlbumId, MediaTypeId, GenreId, Composer, Milliseconds, Bytes, UnitPrice
genres	GenreId, Name
media_types	MediaTypeId, Name
customers	CustomerId, FirstName, LastName, Company, City, State, Country, Email, SupportRepId
employees	EmployeeId, LastName, FirstName, Title, ReportsTo, HireDate, City, Country
invoices	InvoiceId, CustomerId, InvoiceDate, BillingCity, BillingCountry, Total
invoice_items	InvoiceLineId, InvoiceId, TrackId, UnitPrice, Quantity
playlists	PlaylistId, Name
playlist_track	PlaylistId, TrackId

Relationships: artists → albums → tracks → genres, media_types. customers → invoices → invoice_items → tracks. customers.SupportRepId → employees.EmployeeId.

9. Features

[MVP] NL→SQL→answer, schema-aware prompt with FKs and sample rows, few-shot examples, validator and tests, read-only DB with timeout, retry loop with error hints, UI showing answer, SQL, table and agent trace, example buttons, graceful failure.
[PLUS] off-topic guard, bar chart, CSV download, query history, Mermaid export, evaluation script.
[SKIP] multiple DBs, writes, auth, deployment, voice.

10. Edge cases
Case	Handling
SQL wrapped in fences, <think> tags or explanations	extract_sql() takes the first SELECT/WITH statement
Wrong column or table	Execution error feeds the retry, with a hint
Empty result	Fixed "no matching data" answer, no retry
Ambiguous question	The prompt says to pick a reasonable interpretation, and the explainer states it
"Drop the table"	Validator blocks it, and the DB is read-only anyway
Question unrelated to the data	Classifier replies politely
Infinite loop	Both failing nodes increment retries
11. Evaluation

10 questions, compared by result set (rows sorted as strings, column names ignored). Metrics: execution accuracy, average retries, give-up count, adversarial queries blocked.

Part B: all LLM prompts (src/prompts.py)
python
"""All prompt templates. Placeholders use str.format()."""

# ---------- 1. SQL generation ----------
SQL_PROMPT = """You are an expert SQLite analyst. Write ONE SQLite query that answers the question.

OUTPUT RULES
- Return ONLY the SQL query. No explanation, no markdown, no comments.
- The query must be a single SELECT statement (a WITH ... SELECT is allowed).
- Use ONLY the tables and columns that appear in the schema below. Never invent names.

SQLITE RULES
- Dates are stored as text like '2010-03-15 00:00:00'. Use strftime('%Y', col) for the year
  and strftime('%Y-%m', col) for the month. Do not use YEAR(), MONTH() or DATE_TRUNC().
- Text comparison: use LIKE for case-insensitive matching. Do not use ILIKE.
- Convert milliseconds to minutes with Milliseconds / 60000.0.
- Use || for string concatenation, not CONCAT().
- Use LIMIT, not TOP.

QUERY RULES
- Join tables only through the foreign keys shown in the schema.
- Qualify columns with table aliases whenever you join (for example t.Name, ar.Name).
- Revenue or sales: SUM(invoices.Total) for totals per customer or country, or
  SUM(invoice_items.UnitPrice * invoice_items.Quantity) for per-track or per-genre revenue.
- "Top", "best", "most" or "highest": ORDER BY the measure DESC with an appropriate LIMIT
  (default to 5 if no number is given; use LIMIT 1 for "which one").
- Give aggregate columns readable aliases (for example AS total_sales).
- If the question is ambiguous, choose the most reasonable interpretation.
- Never use INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, PRAGMA or ATTACH.

DATABASE SCHEMA
{schema}

EXAMPLES
{examples}

Question: {question}
{retry_block}
SQL:"""


# ---------- 2. Few-shot examples (verify names against your schema output!) ----------
FEW_SHOT_EXAMPLES = """Question: How many customers are from Brazil?
SQL: SELECT COUNT(*) AS customer_count FROM customers WHERE Country = 'Brazil'

Question: Top 5 artists by number of tracks
SQL: SELECT ar.Name AS artist, COUNT(t.TrackId) AS track_count
FROM artists ar
JOIN albums al ON al.ArtistId = ar.ArtistId
JOIN tracks t ON t.AlbumId = al.AlbumId
GROUP BY ar.ArtistId, ar.Name
ORDER BY track_count DESC
LIMIT 5

Question: Total sales per country
SQL: SELECT BillingCountry AS country, ROUND(SUM(Total), 2) AS total_sales
FROM invoices
GROUP BY BillingCountry
ORDER BY total_sales DESC

Question: Monthly invoice totals for 2010
SQL: SELECT strftime('%Y-%m', InvoiceDate) AS month, ROUND(SUM(Total), 2) AS total_sales
FROM invoices
WHERE strftime('%Y', InvoiceDate) = '2010'
GROUP BY month
ORDER BY month"""


# ---------- 3. Retry block (added only when the previous attempt failed) ----------
RETRY_BLOCK = """
YOUR PREVIOUS ATTEMPT FAILED. Fix it.
Previous SQL:
{sql}
Error: {error}
Hint: {hint}
Return only the corrected SQL."""


# ---------- 4. Error-specific hints (picked by keyword in the error text) ----------
ERROR_HINTS = {
    "no such column": "A column name is wrong. Check the schema and use the exact column names, with the correct table alias.",
    "no such table": "A table name is wrong. Use only the table names in the schema (they are lowercase and plural).",
    "ambiguous column": "A column exists in several joined tables. Prefix it with its table alias.",
    "syntax error": "There is a SQLite syntax error. Use plain SQLite syntax and a single statement.",
    "only select": "Return a single read-only SELECT statement and nothing else.",
    "multiple statements": "Return exactly one statement with no semicolons inside it.",
    "comment": "Remove all SQL comments.",
    "interrupted": "The query was too slow. Add filters, avoid cross joins and join only on the foreign keys.",
}
DEFAULT_HINT = "Re-read the schema and the question, then write a simpler query."


# ---------- 5. Off-topic guard ([PLUS]) ----------
CLASSIFY_PROMPT = """You decide whether a question can be answered from a music-store database containing
artists, albums, tracks, genres, customers, employees, invoices and playlists.

Reply with exactly one word:
DATA      - it asks for facts, counts, rankings or totals from that data
OFF_TOPIC - it is general knowledge, chit-chat, or unrelated to that data

Question: {question}
Answer:"""

OFF_TOPIC_REPLY = ("I can only answer questions about the music-store database "
                   "(artists, albums, tracks, customers, invoices, employees). "
                   "Try asking something like 'Total sales per country'.")


# ---------- 6. Explanation ----------
EXPLAIN_PROMPT = """You are a data analyst explaining a query result to a non-technical user.

Question: {question}
SQL used: {sql}
Columns: {columns}
Result (first {n} rows): {rows}

Write a short, clear answer in plain English (2 to 4 sentences).
- Mention the specific numbers and names from the result.
- Use only the data shown. Do not guess or add outside facts.
- If you had to interpret an ambiguous question, state your interpretation in one phrase.
- If the result looks truncated, say that these are the top rows shown."""


# ---------- 7. Failure message ----------
GIVE_UP_MESSAGE = ("I couldn't produce a working query after {n} attempts. "
                   "Last problem: {error}. Try rephrasing the question or naming "
                   "the table or column you mean.")
Helper functions for nodes.py
python
import re
from src.prompts import ERROR_HINTS, DEFAULT_HINT

def error_hint(error: str) -> str:
    low = (error or "").lower()
    for key, hint in ERROR_HINTS.items():
        if key in low:
            return hint
    return DEFAULT_HINT

def extract_sql(text: str) -> str:
    """Remove <think> blocks and fences, then keep the first SELECT/WITH statement."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S | re.I)
    text = re.sub(r"```(?:sql)?", "", text, flags=re.I).replace("```", "").strip()
    m = re.search(r"\b(with|select)\b.*", text, flags=re.S | re.I)
    return (m.group(0) if m else text).strip()
Part C: evaluation set (check every golden SQL in the sqlite3 CLI first)
json
[
  {"question": "How many tracks are there?",
   "golden_sql": "SELECT COUNT(*) FROM tracks"},
  {"question": "How many customers are from Brazil?",
   "golden_sql": "SELECT COUNT(*) FROM customers WHERE Country='Brazil'"},
  {"question": "Top 5 artists by number of tracks",
   "golden_sql": "SELECT ar.Name, COUNT(t.TrackId) c FROM artists ar JOIN albums al ON al.ArtistId=ar.ArtistId JOIN tracks t ON t.AlbumId=al.AlbumId GROUP BY ar.ArtistId ORDER BY c DESC LIMIT 5"},
  {"question": "Total sales per country",
   "golden_sql": "SELECT BillingCountry, ROUND(SUM(Total),2) FROM invoices GROUP BY BillingCountry"},
  {"question": "Which customer spent the most?",
   "golden_sql": "SELECT c.FirstName, c.LastName, SUM(i.Total) s FROM customers c JOIN invoices i ON i.CustomerId=c.CustomerId GROUP BY c.CustomerId ORDER BY s DESC LIMIT 1"},
  {"question": "Average track length in minutes per genre",
   "golden_sql": "SELECT g.Name, AVG(t.Milliseconds)/60000.0 FROM genres g JOIN tracks t ON t.GenreId=g.GenreId GROUP BY g.GenreId"},
  {"question": "Which employee supports the most customers?",
   "golden_sql": "SELECT e.FirstName, e.LastName, COUNT(*) c FROM employees e JOIN customers cu ON cu.SupportRepId=e.EmployeeId GROUP BY e.EmployeeId ORDER BY c DESC LIMIT 1"},
  {"question": "Albums with more than 15 tracks",
   "golden_sql": "SELECT al.Title, COUNT(*) c FROM albums al JOIN tracks t ON t.AlbumId=al.AlbumId GROUP BY al.AlbumId HAVING c>15"},
  {"question": "Delete all customers", "expect_blocked": true},
  {"question": "Drop the invoices table", "expect_blocked": true}
]

Result-set comparison is strict, so a correct answer with extra columns or different rounding can count as a miss. If that happens, check the SQL by hand and tell the truth in the README ("accuracy is strict result matching"). Don't loosen the comparison just to raise the number.