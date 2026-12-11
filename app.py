"""Streamlit interface for the Text-to-SQL Agent."""

from typing import Any

import pandas as pd
import streamlit as st

from src.graph import run_agent


def display_result(result: dict[str, Any]) -> None:
    """Display an agent answer, generated SQL, results, retries, and trace."""
    st.subheader("Answer")
    st.write(result.get("answer", ""))

    st.subheader("Generated SQL")
    st.code(result.get("sql", ""), language="sql")

    st.subheader("Query results")
    columns = result.get("columns", [])
    rows = result.get("rows", [])
    if columns:
        st.dataframe(pd.DataFrame(rows, columns=columns), use_container_width=True)
    else:
        st.info("The query returned no columns.")

    st.metric("Retries", result.get("retries", 0))
    with st.expander("Execution trace"):
        trace = result.get("trace", [])
        if trace:
            for event in trace:
                st.write(f"- {event}")
        else:
            st.write("No trace events were recorded.")


st.set_page_config(page_title="Text-to-SQL Agent", page_icon="📊")
st.title("Text-to-SQL Agent")
st.caption("Ask a question about the music-store database in plain English.")

with st.form("question_form"):
    question = st.text_input("Your question", placeholder="For example: How many customers are from Brazil?")
    submitted = st.form_submit_button("Run question", type="primary")

if submitted:
    if not question.strip():
        st.warning("Enter a question to continue.")
    else:
        with st.spinner("Working on your question..."):
            try:
                st.session_state["agent_result"] = run_agent(question.strip())
                st.session_state.pop("agent_error", None)
            except Exception as error:
                st.session_state["agent_error"] = f"{type(error).__name__}: {error}"
                st.session_state.pop("agent_result", None)

if st.session_state.get("agent_error"):
    st.error(f"The agent could not complete the request. {st.session_state['agent_error']}")

result = st.session_state.get("agent_result")
if result:
    if result.get("error"):
        st.error(f"The query could not be completed: {result['error']}")
    display_result(result)
