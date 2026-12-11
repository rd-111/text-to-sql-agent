"""LangGraph workflow for the MVP text-to-SQL agent."""

from typing import Any

from langgraph.graph import END, START, StateGraph

from src.config import MAX_RETRIES
from src.nodes import (
    AgentState,
    execute_node,
    explain_node,
    generate_sql_node,
    get_schema_node,
    give_up_node,
    validate_node,
)


def after_validate(state: AgentState) -> str:
    """Route validation failures to retry or give-up, otherwise execute."""
    if state.get("error"):
        return "generate_sql" if state.get("retries", 0) < MAX_RETRIES else "give_up"
    return "execute"


def after_execute(state: AgentState) -> str:
    """Route execution failures to retry or give-up, otherwise explain."""
    if state.get("error"):
        return "generate_sql" if state.get("retries", 0) < MAX_RETRIES else "give_up"
    return "explain"


def build_graph() -> Any:
    """Build and compile the MVP text-to-SQL workflow."""
    workflow = StateGraph(AgentState)
    workflow.add_node("get_schema", get_schema_node)
    workflow.add_node("generate_sql", generate_sql_node)
    workflow.add_node("validate", validate_node)
    workflow.add_node("execute", execute_node)
    workflow.add_node("explain", explain_node)
    workflow.add_node("give_up", give_up_node)

    workflow.add_edge(START, "get_schema")
    workflow.add_edge("get_schema", "generate_sql")
    workflow.add_edge("generate_sql", "validate")
    workflow.add_conditional_edges(
        "validate",
        after_validate,
        {"execute": "execute", "generate_sql": "generate_sql", "give_up": "give_up"},
    )
    workflow.add_conditional_edges(
        "execute",
        after_execute,
        {"explain": "explain", "generate_sql": "generate_sql", "give_up": "give_up"},
    )
    workflow.add_edge("explain", END)
    workflow.add_edge("give_up", END)
    return workflow.compile()


def run_agent(question: str) -> dict[str, Any]:
    """Invoke the workflow for one user question."""
    initial_state: AgentState = {
        "question": question,
        "schema": "",
        "intent": "data",
        "sql": "",
        "columns": [],
        "rows": [],
        "error": None,
        "retries": 0,
        "answer": "",
        "trace": [],
    }
    return build_graph().invoke(initial_state)


def export_mermaid() -> str:
    """Export the workflow diagram as Mermaid text."""
    raise NotImplementedError
