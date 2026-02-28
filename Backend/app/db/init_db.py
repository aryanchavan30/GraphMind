from app.db.database import engine, Base
from app.db.models import User, RefreshToken, Workflow, WorkflowExecution, WorkflowVersion  # noqa: F401 — ensure models are registered


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
