"""Read-only database query interface."""

from typing import Any


def run_query(sql: str) -> tuple[list[str], list[tuple[Any, ...]]]:
    """Run a read-only SQL query with a bounded execution time."""
    raise NotImplementedError
