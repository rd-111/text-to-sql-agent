cd ~/text-to-sql-agent

cat > README.md <<'EOF'
# Text-to-SQL Agent

An AI-powered Text-to-SQL application that allows users to interact with relational databases using natural language instead of writing SQL queries manually.

The application uses LangGraph to orchestrate an intelligent agent workflow that understands user questions, generates SQL queries using an LLM, validates the generated SQL, executes queries against an SQLite database, and converts the results into human-readable answers.

## Problem Statement

Interacting with databases traditionally requires knowledge of SQL. This project simplifies database interaction by allowing users to ask questions in plain English and receive meaningful answers without manually writing SQL queries.

## Key Features

- Natural language to SQL query generation.
- LangGraph-based agent orchestration.
- Sarvam AI and Google Gemini provider support.
- SQL query validation before execution.
- Automatic error handling and retry mechanism.
- SQLite database integration.
- Human-readable response generation.
- Interactive Streamlit web interface.
- Command-line interface.
- Automated test suite.

## Architecture

```text
             User Question
                   |
                   v
             LangGraph Agent
                   |
                   v
             Question Analysis
                   |
                   v
             SQL Generation
                   |
                   v
              SQL Validator
                   |
             +-----+-----+
             |           |
          Invalid      Valid
             |           |
             v           v
          Retry      SQLite DB
             |           |
             +           v
                    Query Results
                         |
                         v
                  Answer Generation
                         |
                         v
                   Final Answer
