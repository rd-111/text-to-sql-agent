"""Tests for safe SQL validation and normalization."""

import pytest

from src.config import ROW_LIMIT
from src.validator import validate_sql


def test_accepts_select_query() -> None:
    """Accept a SELECT and add the configured row limit."""
    assert validate_sql("SELECT Name FROM artists") == f"SELECT Name FROM artists LIMIT {ROW_LIMIT}"


def test_accepts_with_query() -> None:
    """Accept a WITH query and add the configured row limit."""
    query = "WITH names AS (SELECT Name FROM artists) SELECT Name FROM names"
    assert validate_sql(query) == f"{query} LIMIT {ROW_LIMIT}"


def test_strips_whitespace_code_fence_and_trailing_semicolon() -> None:
    """Normalize surrounding whitespace, SQL fences, and one trailing semicolon."""
    assert validate_sql("  ```sql\nSELECT Name FROM artists;\n```  ") == (
        f"SELECT Name FROM artists LIMIT {ROW_LIMIT}"
    )


def test_preserves_existing_limit() -> None:
    """Keep an existing LIMIT clause unchanged."""
    assert validate_sql("SELECT Name FROM artists LIMIT 5") == "SELECT Name FROM artists LIMIT 5"


def test_rejects_multiple_statements() -> None:
    """Reject more than one SQL statement."""
    with pytest.raises(ValueError, match="Multiple SQL statements"):
        validate_sql("SELECT 1; SELECT 2")


@pytest.mark.parametrize("query", ["SELECT 1 -- comment", "SELECT /* comment */ 1"])
def test_rejects_comments(query: str) -> None:
    """Reject SQL line and block comments."""
    with pytest.raises(ValueError, match="comments are not allowed"):
        validate_sql(query)


@pytest.mark.parametrize(
    "query",
    [
        "INSERT INTO things VALUES (1)",
        "SELECT 1; DROP TABLE things",
        "SELECT 1 WHERE 1 = (DELETE FROM things)",
        "WITH x AS (SELECT 1) SELECT * FROM x WHERE x = PRAGMA",
    ],
)
def test_rejects_destructive_statements_and_keywords(query: str) -> None:
    """Reject statements or expressions containing forbidden SQL keywords."""
    with pytest.raises(ValueError):
        validate_sql(query)


def test_allows_forbidden_words_inside_string_literals() -> None:
    """Allow forbidden keyword text when it appears only inside SQL strings."""
    query = "SELECT 'drop and delete' AS message, 'attach' AS action"
    assert validate_sql(query) == f"{query} LIMIT {ROW_LIMIT}"


def test_rejects_non_select_statement() -> None:
    """Reject statements that do not begin with SELECT or WITH."""
    with pytest.raises(ValueError, match="Only SELECT or WITH"):
        validate_sql("EXPLAIN SELECT 1")
