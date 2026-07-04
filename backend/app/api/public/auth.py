from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RequireAuth, get_db
from app.core.rate_limit import limiter
from app.schemas.auth import (
    AppleOAuthRequest,
    GoogleOAuthRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    TokenResponse,
)
from app.services import auth_service, oauth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
@limiter.limit("5/minute")
async def login(
    request: Request,
    body: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    user = await auth_service.authenticate(db, body.email, body.password)
    return await auth_service.issue_tokens(db, user)


@router.post("/oauth/google", response_model=TokenResponse)
@limiter.limit("10/minute")
async def oauth_google(
    request: Request,
    body: GoogleOAuthRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    return await oauth_service.login_with_google(db, body.id_token)


@router.post("/oauth/apple", response_model=TokenResponse)
@limiter.limit("10/minute")
async def oauth_apple(
    request: Request,
    body: AppleOAuthRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    return await oauth_service.login_with_apple(db, body.id_token, body.full_name)


@router.post("/refresh", response_model=TokenResponse)
@limiter.limit("20/minute")
async def refresh(
    request: Request,
    body: RefreshRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    return await auth_service.refresh_tokens(db, body.refresh_token)


@router.post("/logout", status_code=204)
async def logout(
    body: LogoutRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireAuth,
) -> None:
    await auth_service.logout(db, current_user, body.refresh_token)
