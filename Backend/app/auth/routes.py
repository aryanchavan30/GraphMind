import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_session
from app.db.models import User, RefreshToken
from app.auth.security import (
    hash_password,
    verify_password,
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
    create_refresh_token_jwt,
    decode_refresh_token,
    refresh_token_expiry,
)
from app.auth.dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


# --------------- Schemas ---------------

class SignUpRequest(BaseModel):
    name: str
    email: EmailStr
    password: str

class SignInRequest(BaseModel):
    email: EmailStr
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    id: str
    name: str
    email: str


# --------------- Helpers ---------------

async def _create_tokens(user: User, session: AsyncSession) -> TokenResponse:
    """Create a fresh access + refresh token pair and persist the refresh token."""
    access_token = create_access_token(user.id)

    raw_refresh = generate_refresh_token()
    token_hash = hash_refresh_token(raw_refresh)
    refresh_jwt = create_refresh_token_jwt(user.id, raw_refresh)

    db_token = RefreshToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=refresh_token_expiry(),
    )
    session.add(db_token)
    await session.commit()

    return TokenResponse(access_token=access_token, refresh_token=refresh_jwt)


# --------------- Endpoints ---------------

@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def signup(body: SignUpRequest, session: AsyncSession = Depends(get_session)):
    # Password arrives as a SHA-256 hex hash (64 chars) from the frontend.
    # Length validation happens client-side before hashing.
    if not body.password or len(body.password) < 8:
        raise HTTPException(status_code=400, detail="Invalid password")

    # Check duplicate email
    existing = await session.execute(select(User).where(User.email == body.email.lower()))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        name=body.name.strip(),
        email=body.email.lower().strip(),
        hashed_password=hash_password(body.password),
    )
    session.add(user)
    await session.flush()  # get user.id before creating tokens

    return await _create_tokens(user, session)


@router.post("/signin", response_model=TokenResponse)
async def signin(body: SignInRequest, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(User).where(User.email == body.email.lower()))
    user = result.scalar_one_or_none()

    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return await _create_tokens(user, session)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest, session: AsyncSession = Depends(get_session)):
    from jose import JWTError
    try:
        payload = decode_refresh_token(body.refresh_token)
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    raw_token = payload.get("jti")
    user_id = payload.get("sub")
    if not raw_token or not user_id:
        raise HTTPException(status_code=401, detail="Malformed refresh token")

    token_hash = hash_refresh_token(raw_token)

    # Find the token in DB
    result = await session.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked == False,
        )
    )
    db_token = result.scalar_one_or_none()

    if not db_token:
        # Possible token reuse attack — revoke all tokens for this user
        await session.execute(
            delete(RefreshToken).where(RefreshToken.user_id == uuid.UUID(user_id))
        )
        await session.commit()
        raise HTTPException(status_code=401, detail="Refresh token revoked or reused")

    if db_token.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Refresh token expired")

    # Rotate: revoke old token, issue new pair
    db_token.revoked = True
    await session.flush()

    user = await session.get(User, db_token.user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return await _create_tokens(user, session)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    body: RefreshRequest,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    """Revoke the provided refresh token."""
    from jose import JWTError
    try:
        payload = decode_refresh_token(body.refresh_token)
    except JWTError:
        return  # already invalid, nothing to revoke

    raw_token = payload.get("jti")
    if not raw_token:
        return

    token_hash = hash_refresh_token(raw_token)
    result = await session.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.user_id == user.id,
        )
    )
    db_token = result.scalar_one_or_none()
    if db_token:
        db_token.revoked = True
        await session.commit()


@router.get("/me", response_model=UserResponse)
async def get_me(user: User = Depends(get_current_user)):
    return UserResponse(id=str(user.id), name=user.name, email=user.email)
