"""
PostgreSQL-backed checkpointer for LangGraph durable execution.
Uses the already-installed langgraph-checkpoint-postgres package.
"""

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

_checkpointer: AsyncPostgresSaver | None = None


async def get_checkpointer() -> AsyncPostgresSaver:
    """Return a singleton async checkpointer, creating it on first call."""
    global _checkpointer
    if _checkpointer is None:
        from app.db.database import DATABASE_URL

        # langgraph-checkpoint-postgres needs a psycopg-style connection string
        # Convert asyncpg URL to psycopg-compatible format
        conn_str = DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")
        _checkpointer = AsyncPostgresSaver.from_conn_string(conn_str)
        await _checkpointer.setup()  # creates checkpoint tables if needed
    return _checkpointer
