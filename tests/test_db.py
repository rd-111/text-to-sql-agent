"""Tests for read-only SQLite query execution."""

import pytest

import src.db as db


def test_runs_select_against_chinook() -> None:
    """Execute a successful read-only query against the configured Chinook DB."""
    columns, rows = db.run_query("SELECT Name FROM artists ORDER BY Name LIMIT 2")

    assert columns == ["Name"]
    assert len(rows) == 2
    assert all(isinstance(row[0], str) for row in rows)


def test_returns_column_names_and_rows() -> None:
    """Return result column names alongside database rows."""
    columns, rows = db.run_query("SELECT 1 AS value, 'hello' AS label")

    assert columns == ["value", "label"]
    assert rows == [(1, "hello")]


def test_returns_empty_result() -> None:
    """Return an empty row list when a SELECT matches no rows."""
    columns, rows = db.run_query("SELECT Name FROM artists WHERE 1 = 0")

    assert columns == ["Name"]
    assert rows == []


def test_read_only_connection_rejects_writes() -> None:
    """Reject write statements through SQLite read-only connection mode."""
    with pytest.raises(RuntimeError, match="SQLite query failed"):
        db.run_query("CREATE TABLE forbidden_write (id INTEGER)")


def test_database_connection_error_is_clear(monkeypatch: pytest.MonkeyPatch) -> None:
    """Report a clear database error when the configured file is unavailable."""
    monkeypatch.setattr(db, "DB_PATH", "/nonexistent/path/chinook.db")

    with pytest.raises(RuntimeError, match="SQLite query failed"):
        db.run_query("SELECT 1")
