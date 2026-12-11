"""MVP prompt templates. Placeholders use str.format()."""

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

RETRY_BLOCK = """
YOUR PREVIOUS ATTEMPT FAILED. Fix it.
Previous SQL:
{sql}
Error: {error}
Hint: {hint}
Return only the corrected SQL."""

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

GIVE_UP_MESSAGE = (
    "I couldn't produce a working query after {n} attempts. "
    "Last problem: {error}. Try rephrasing the question or naming "
    "the table or column you mean."
)
