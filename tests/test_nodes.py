"""Focused tests for MVP agent state and node behavior."""

from typing import Any

import pytest

import src.nodes as nodes


def _state(**updates: Any) -> nodes.AgentState:
    """Build a complete agent state with optional overridden values."""
    state: nodes.AgentState = {
        "question": "How many artists are there?",
        "schema": "Table: artists",
        "intent": "data",
        "sql": "SELECT COUNT(*) FROM artists",
        "columns": [],
        "rows": [],
        "error": None,
        "retries": 0,
        "answer": "",
        "trace": [],
    }
    state.update(updates)
    return state


def test_agent_state_initialization() -> None:
    """Provide all fields required by the documented agent state."""
    state = _state()

    assert set(state) == set(nodes.AgentState.__annotations__)
    assert state["retries"] == 0
    assert state["error"] is None
    assert state["trace"] == []


def test_extract_sql_from_think_block_and_fences() -> None:
    """Extract the query while removing reasoning blocks and markdown fences."""
    text = "<think>considering tables</think>```sql\nSELECT Name FROM artists\n```"

    assert nodes.extract_sql(text) == "SELECT Name FROM artists"


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        ("no such column: Artist", "A column name is wrong."),
        ("no such table: artist", "A table name is wrong."),
        ("miscellaneous problem", nodes.DEFAULT_HINT),
    ],
)
def test_error_hint(error: str, expected: str) -> None:
    """Choose a specific retry hint or the default hint."""
    assert nodes.error_hint(error).startswith(expected)


def test_validation_error_increments_retry_and_preserves_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Store validation failures and increment retries."""
    def reject_query(sql: str) -> str:
        """Simulate a validator failure."""
        raise ValueError("Only SELECT or WITH queries are allowed.")

    monkeypatch.setattr(nodes, "validate_sql", reject_query)
    result = nodes.validate_node(_state(retries=1))

    assert result["error"] == "Only SELECT or WITH queries are allowed."
    assert result["retries"] == 2
    assert "SQL validation failed" in result["trace"][-1]


def test_execution_error_increments_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    """Store execution failures and increment retries."""
    def fail_query(sql: str) -> tuple[list[str], list[tuple[Any, ...]]]:
        """Simulate a database execution error."""
        raise RuntimeError("no such table: missing")

    monkeypatch.setattr(nodes, "run_query", fail_query)
    result = nodes.execute_node(_state(retries=2))

    assert result["error"] == "no such table: missing"
    assert result["retries"] == 3
    assert "Query execution failed" in result["trace"][-1]


def test_empty_results_skip_llm_explanation(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return a fixed empty-result answer without calling the LLM."""
    def unexpected_llm_call(prompt: str) -> str:
        """Fail the test if an empty result invokes the LLM."""
        raise AssertionError("LLM should not be called for empty results")

    monkeypatch.setattr(nodes, "llm_text", unexpected_llm_call)
    result = nodes.explain_node(_state(rows=[]))

    assert result["answer"] == "No matching data was found."
    assert "skipped explanation call" in result["trace"][-1]


def test_explain_uses_mocked_llm_for_results(monkeypatch: pytest.MonkeyPatch) -> None:
    """Use the explanation prompt when query results are present."""
    prompts: list[str] = []

    def mocked_llm(prompt: str) -> str:
        """Capture prompt and return a fixed explanation."""
        prompts.append(prompt)
        return "There are two artists."

    monkeypatch.setattr(nodes, "llm_text", mocked_llm)
    result = nodes.explain_node(_state(columns=["count"], rows=[(2,)]))

    assert result["answer"] == "There are two artists."
    assert len(prompts) == 1
    assert "Result (first 1 rows): [(2,)]" in prompts[0]


def test_generate_sql_uses_mocked_llm_and_extracts_query(monkeypatch: pytest.MonkeyPatch) -> None:
    """Build a generation prompt and extract SQL without a provider call."""
    prompts: list[str] = []

    def mocked_llm(prompt: str) -> str:
        """Capture prompt and return fenced SQL."""
        prompts.append(prompt)
        return "```sql\nSELECT COUNT(*) FROM artists\n```"

    monkeypatch.setattr(nodes, "llm_text", mocked_llm)
    result = nodes.generate_sql_node(_state())

    assert result["sql"] == "SELECT COUNT(*) FROM artists"
    assert "Table: artists" in prompts[0]
    assert "Question: How many artists are there?" in prompts[0]
    assert "YOUR PREVIOUS ATTEMPT FAILED" not in prompts[0]
