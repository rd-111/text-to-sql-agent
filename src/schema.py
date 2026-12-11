"""Database schema discovery interfaces."""


def get_schema() -> str:
    """Return database tables, columns, keys, and sample rows."""
    raise NotImplementedError


def get_table_names() -> list[str]:
    """Return table names discovered from the database."""
    raise NotImplementedError
