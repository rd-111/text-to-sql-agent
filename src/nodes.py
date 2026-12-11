"""LangGraph state and node functions for the MVP agent."""

import re
from typing import Any, TypedDict

from src.config import EXPLAIN_ROWS, MAX_RETRIES
from src.db import run_query
from src.llm import llm_text
from src.prompts import (
    DEFAULT_HINT,
    ERROR_HINTS,
    EXPLAIN_PROMPT,
    FEW_SHOT_EXAMPLES,
    GIVE_UP_MESSAGE,
    RETRY_BLOCK,
    SQL_PROMPT,
)
from src.schema import get_schema
from src.validator import validate_sql


class AgentState(TypedDict):
    """State passed between agent graph nodes."""

    question: str
    schema: str
    intent: str
    sql: str
    columns: list[str]
    rows: list[tuple[Any, ...]]
    error: str | None
    retries: int
    answer: str
    trace: list[str]


def error_hint(error: str) -> str:
    """Return a concise hint based on an error message."""
    low = (error or "").lower()
    for key, hint in ERROR_HINTS.items():
        if key in low:
            return hint
    return DEFAULT_HINT


def extract_sql(text: str) -> str:
    """Remove think blocks and fences, then keep the first SELECT or WITH statement."""
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"```(?:sql)?", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.replace("```", "").strip()
    match = re.search(r"\b(with|select)\b.*", cleaned, flags=re.DOTALL | re.IGNORECASE)
    return (match.group(0) if match else cleaned).strip()


def _append_trace(state: dict[str, Any], message: str) -> list[str]:
    """Return the trace with one event appended."""
    return [*state.get("trace", []), message]


def get_schema_node(state: dict[str, Any]) -> dict[str, Any]:
    """Populate the agent state with the discovered database schema."""
    schema = get_schema()
    return {"schema": schema, "trace": _append_trace(state, "Loaded database schema.")}


def generate_sql_node(state: dict[str, Any]) -> dict[str, Any]:
    """Generate SQL from the question, schema, and any prior error."""
    retry_block = ""
    if state.get("error"):
        retry_block = RETRY_BLOCK.format(
            sql=state.get("sql", ""),
            error=state["error"],
            hint=error_hint(state["error"]),
        )
    prompt = SQL_PROMPT.format(
        schema=state.get("schema", ""),
        examples=FEW_SHOT_EXAMPLES,
        question=state["question"],
        retry_block=retry_block,
    )
    sql = extract_sql(llm_text(prompt))
    return {"sql": sql, "trace": _append_trace(state, "Generated SQL.")}


def validate_node(state: dict[str, Any]) -> dict[str, Any]:
    """Validate generated SQL and update retry state on failure."""
    try:
        sql = validate_sql(state["sql"])
        return {
            "sql": sql,
            "error": None,
            "trace": _append_trace(state, "SQL validation passed."),
        }
    except Exception as error:
        return {
            "error": str(error),
            "retries": state.get("retries", 0) + 1,
            "trace": _append_trace(state, f"SQL validation failed: {error}"),
        }


def execute_node(state: dict[str, Any]) -> dict[str, Any]:
    """Execute validated SQL and update result or error state."""
    try:
        columns, rows = run_query(state["sql"])
        return {
            "columns": columns,
            "rows": rows,
            "error": None,
            "trace": _append_trace(state, f"Query executed successfully ({len(rows)} rows)."),
        }
    except Exception as error:
        return {
            "error": str(error),
            "retries": state.get("retries", 0) + 1,
            "trace": _append_trace(state, f"Query execution failed: {error}"),
        }


def explain_node(state: dict[str, Any]) -> dict[str, Any]:
    """Explain query results in plain language."""
    rows = state.get("rows", [])
    if not rows:
        return {
            "answer": "No matching data was found.",
            "trace": _append_trace(state, "No rows found; skipped explanation call."),
        }
    shown_rows = rows[:EXPLAIN_ROWS]
    prompt = EXPLAIN_PROMPT.format(
        question=state["question"],
        sql=state["sql"],
        columns=state.get("columns", []),
        n=len(shown_rows),
        rows=shown_rows,
    )
    answer = llm_text(prompt)
    return {"answer": answer, "trace": _append_trace(state, "Explained query results.")}


def give_up_node(state: dict[str, Any]) -> dict[str, Any]:
    """Return a friendly message after retries are exhausted."""
    answer = GIVE_UP_MESSAGE.format(
        n=MAX_RETRIES,
        error=state.get("error") or "an unknown error",
    )
    return {"answer": answer, "trace": _append_trace(state, "Stopped after retry limit.")}
