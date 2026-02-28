from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_session
from app.db.models import User, UserSettings
from app.auth.dependencies import get_current_user

router = APIRouter()

# Keys that should be masked when returned to the client
_MASKED_KEYS = {"openai_api_key", "groq_api_key", "tavily_api_key", "mysql_password", "postgres_connection_string", "langsmith_api_key"}


def _mask(value: str) -> str:
    """Show only the last 4 characters of a secret."""
    if not value or len(value) <= 4:
        return "****"
    return "*" * (len(value) - 4) + value[-4:]


class SettingsUpdate(BaseModel):
    settings: dict


@router.get("/settings")
async def get_settings(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(
        select(UserSettings).where(UserSettings.user_id == user.id)
    )
    row = result.scalar_one_or_none()
    if not row:
        return {"settings": {}}

    # Return masked copy
    masked = {}
    for k, v in row.settings_data.items():
        if k in _MASKED_KEYS and v:
            masked[k] = _mask(v)
        else:
            masked[k] = v
    return {"settings": masked}


@router.put("/settings")
async def update_settings(
    body: SettingsUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(
        select(UserSettings).where(UserSettings.user_id == user.id)
    )
    row = result.scalar_one_or_none()

    incoming = body.settings

    if row is None:
        row = UserSettings(user_id=user.id, settings_data=incoming)
        session.add(row)
    else:
        # Partial merge: only update keys that are present in the request.
        # If a masked value (e.g. "****xxxx") is sent back, skip it to avoid overwriting.
        merged = dict(row.settings_data)
        for k, v in incoming.items():
            if k in _MASKED_KEYS and v and v.startswith("*"):
                continue  # ignore masked echo-back
            merged[k] = v
        row.settings_data = merged

    await session.commit()
    return {"ok": True}
