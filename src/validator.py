"""Read-only SQL validation interface."""


def validate_sql(sql: str) -> str:
    """Validate SQL safety and return the normalized query."""
    raise NotImplementedError
