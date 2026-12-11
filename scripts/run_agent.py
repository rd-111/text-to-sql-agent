"""Interactive command-line interface for the Text-to-SQL Agent."""

import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.graph import run_agent


def print_result(result: dict[str, Any]) -> None:
    """Print the answer, SQL, query result, retry count, and trace."""
    print(f"\nAnswer: {result.get('answer', '')}")
    print(f"\nSQL:\n{result.get('sql', '')}")

    columns = result.get("columns", [])
    rows = result.get("rows", [])
    print("\nResults:")
    if columns:
        print(" | ".join(str(column) for column in columns))
    if rows:
        for row in rows:
            print(" | ".join(str(value) for value in row))
    else:
        print("(no rows)")

    print(f"\nRetries: {result.get('retries', 0)}")
    print("Execution trace:")
    for event in result.get("trace", []):
        print(f"- {event}")


def main() -> None:
    """Run the interactive question loop until the user exits."""
    print("Text-to-SQL Agent. Type 'exit' to quit.")
    while True:
        try:
            question = input("\nQuestion: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return

        if question.lower() == "exit":
            print("Goodbye.")
            return
        if not question:
            continue

        try:
            print_result(run_agent(question))
        except Exception as error:
            print(f"\nAgent error ({type(error).__name__}): {error}")


if __name__ == "__main__":
    main()
