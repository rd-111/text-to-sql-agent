"""LangGraph workflow interfaces for the MVP agent."""

from typing import Any


def after_validate(state: dict[str, Any]) -> str:
    """Route validated queries to execution or retry handling."""
    raise NotImplementedError


def after_execute(state: dict[str, Any]) -> str:
    """Route query results to explanation or retry handling."""
    raise NotImplementedError


def build_graph() -> Any:
    """Build and compile the text-to-SQL LangGraph workflow."""
    raise NotImplementedError


def run_agent(question: str) -> dict[str, Any]:
    """Run the agent for one user question."""
    raise NotImplementedError


def export_mermaid() -> str:
    """Export the workflow diagram as Mermaid text."""
    raise NotImplementedError
