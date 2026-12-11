"""Read-only SQLite query execution."""

import sqlite3
import time
from pathlib import Path
from typing import Any

from src.config import DB_PATH, ROW_LIMIT

_QUERY_TIMEOUT_SECONDS = 5.0


def run_query(sql: str) -> tuple[list[str], list[tuple[Any, ...]]]:
    """Run a read-only SQL query with a five-second timeout and row cap."""
    connection: sqlite3.Connection | None = None
    try:
        database_uri = f"{Path(DB_PATH).resolve().as_uri()}?mode=ro"
        connection = sqlite3.connect(database_uri, uri=True)
        deadline = time.monotonic() + _QUERY_TIMEOUT_SECONDS
        connection.set_progress_handler(
            lambda: 1 if time.monotonic() >= deadline else 0,
            1000,
        )
        cursor = connection.execute(sql)
        columns = [description[0] for description in cursor.description or []]
        rows = cursor.fetchmany(ROW_LIMIT)
        return columns, rows
    except sqlite3.Error as error:
        raise RuntimeError(f"SQLite query failed: {error}") from error
    finally:
        if connection is not None:
            connection.close()
