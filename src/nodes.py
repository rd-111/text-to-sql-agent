"""LangGraph node interfaces for the MVP agent."""

from typing import Any

from src.prompts import DEFAULT_HINT, ERROR_HINTS


def error_hint(error: str) -> str:
    """Return a concise hint based on an error message."""
    raise NotImplementedError


def extract_sql(text: str) -> str:
    """Extract the first SELECT or WITH statement from model output."""
    raise NotImplementedError


def get_schema_node(state: dict[str, Any]) -> dict[str, Any]:
    """Populate the agent state with the discovered database schema."""
    raise NotImplementedError


def generate_sql_node(state: dict[str, Any]) -> dict[str, Any]:
    """Generate SQL from the question, schema, and any prior error."""
    raise NotImplementedError


def validate_node(state: dict[str, Any]) -> dict[str, Any]:
    """Validate generated SQL and update retry state on failure."""
    raise NotImplementedError


def execute_node(state: dict[str, Any]) -> dict[str, Any]:
    """Execute validated SQL and update result or error state."""
    raise NotImplementedError


def explain_node(state: dict[str, Any]) -> dict[str, Any]:
    """Explain query results in plain language."""
    raise NotImplementedError


def give_up_node(state: dict[str, Any]) -> dict[str, Any]:
    """Return a friendly message after retries are exhausted."""
    raise NotImplementedError
