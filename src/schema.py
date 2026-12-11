"""Database schema discovery helpers."""

import sqlite3
from typing import Any

from src.config import DB_PATH


def _get_table_names(connection: sqlite3.Connection) -> list[str]:
    """Read user table names from SQLite metadata."""
    rows = connection.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    return [str(row[0]) for row in rows]


def get_table_names() -> list[str]:
    """Return table names discovered from the configured database."""
    connection: sqlite3.Connection | None = None
    try:
        connection = sqlite3.connect(DB_PATH)
        return _get_table_names(connection)
    except sqlite3.Error as error:
        raise RuntimeError(f"Could not read table names from {DB_PATH}: {error}") from error
    finally:
        if connection is not None:
            connection.close()


def _quote_identifier(identifier: str) -> str:
    """Quote an SQLite identifier safely."""
    return '"' + identifier.replace('"', '""') + '"'


def _table_description(connection: sqlite3.Connection, table: str) -> str:
    """Format columns, key relationships, and sample rows for a table."""
    quoted_table = _quote_identifier(table)
    columns = connection.execute(f"PRAGMA table_info({quoted_table})").fetchall()
    foreign_keys = connection.execute(f"PRAGMA foreign_key_list({quoted_table})").fetchall()
    sample_rows = connection.execute(f"SELECT * FROM {quoted_table} LIMIT 3").fetchall()

    column_lines = [
        f"  - {column[1]}: {column[2] or 'unspecified'}"
        f"{' PRIMARY KEY' if column[5] else ''}"
        for column in columns
    ]
    foreign_key_lines = [
        f"  - {foreign_key[3]} -> {foreign_key[2]}.{foreign_key[4]}"
        for foreign_key in foreign_keys
    ]
    if sample_rows:
        samples = "\n".join(f"  {row!r}" for row in sample_rows)
    else:
        samples = "  (no rows)"

    return "\n".join(
        [
            f"Table: {table}",
            "Columns:",
            *(column_lines or ["  (no columns)"]),
            "Foreign keys:",
            *(foreign_key_lines or ["  (none)"]),
            "Sample rows:",
            samples,
        ]
    )


def get_schema() -> str:
    """Return table columns, keys, relationships, and up to three sample rows."""
    connection: sqlite3.Connection | None = None
    try:
        connection = sqlite3.connect(DB_PATH)
        tables = _get_table_names(connection)
        if not tables:
            return "No tables found in the database."
        return "\n\n".join(_table_description(connection, table) for table in tables)
    except sqlite3.Error as error:
        raise RuntimeError(f"Could not read schema from {DB_PATH}: {error}") from error
    finally:
        if connection is not None:
            connection.close()
