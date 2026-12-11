"""Validate SQL queries against the project's read-only safety rules."""

import re

from src.config import ROW_LIMIT

_FORBIDDEN_KEYWORDS = {
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "CREATE",
    "REPLACE",
    "ATTACH",
    "DETACH",
    "PRAGMA",
    "VACUUM",
    "TRUNCATE",
}
_KEYWORD_PATTERN = re.compile(r"\b(" + "|".join(_FORBIDDEN_KEYWORDS) + r")\b", re.IGNORECASE)


def _without_string_literals(sql: str) -> str:
    """Mask quoted SQL strings while preserving query character positions."""
    return re.sub(
        r"'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"",
        lambda match: " " * len(match.group(0)),
        sql,
    )


def validate_sql(sql: str) -> str:
    """Validate and normalize a single read-only SELECT or WITH query."""
    query = sql.strip()
    query = re.sub(r"^```(?:sql)?\s*|\s*```$", "", query, flags=re.IGNORECASE).strip()
    if query.endswith(";"):
        query = query[:-1].rstrip()

    if not query:
        raise ValueError("SQL query is empty.")
    outside_strings = _without_string_literals(query)
    if "--" in outside_strings or "/*" in outside_strings or "*/" in outside_strings:
        raise ValueError("SQL comments are not allowed.")
    if ";" in outside_strings:
        raise ValueError("Multiple SQL statements are not allowed.")
    if not re.match(r"^(SELECT|WITH)\b", query, flags=re.IGNORECASE):
        raise ValueError("Only SELECT or WITH queries are allowed.")
    keyword = _KEYWORD_PATTERN.search(outside_strings)
    if keyword:
        assert keyword is not None
        raise ValueError(f"Forbidden SQL keyword: {keyword.group(1).upper()}.")
    if not re.search(r"\bLIMIT\b", outside_strings, flags=re.IGNORECASE):
        query = f"{query} LIMIT {ROW_LIMIT}"
    return query
