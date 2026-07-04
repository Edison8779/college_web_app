from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import OAuthProvider, UserRole
from app.integrations import apple_oauth, google_oauth
from app.models.user import OAuthAccount, Role, User
from app.schemas.auth import TokenResponse
from app.services import auth_service


async def _get_role_id(db: AsyncSession, role_name: UserRole) -> int:
    result = await db.execute(select(Role).where(Role.name == role_name))
    role = result.scalar_one()
    return role.id


async def _find_or_create_oauth_user(
    db: AsyncSession,
    provider: OAuthProvider,
    provider_user_id: str,
    email: str,
) -> User:
    result = await db.execute(
        select(OAuthAccount)
        .options(selectinload(OAuthAccount.user).selectinload(User.role))
        .where(OAuthAccount.provider == provider)
        .where(OAuthAccount.provider_user_id == provider_user_id)
    )
    oauth_account = result.scalar_one_or_none()
    if oauth_account:
        return oauth_account.user

    result = await db.execute(
        select(User).options(selectinload(User.role)).where(User.email == email)
    )
    user = result.scalar_one_or_none()
    if user is None:
        student_role_id = await _get_role_id(db, UserRole.STUDENT)
        user = User(
            email=email,
            password_hash=None,
            role_id=student_role_id,
            is_active=True,
        )
        db.add(user)
        await db.flush()

    db.add(
        OAuthAccount(
            user_id=user.id,
            provider=provider,
            provider_user_id=provider_user_id,
        )
    )
    await db.flush()
    await db.refresh(user, ["role"])
    return user


async def login_with_google(db: AsyncSession, id_token: str) -> TokenResponse:
    try:
        payload = await google_oauth.verify_id_token(id_token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Google token verification failed: {exc}",
        ) from exc

    user = await _find_or_create_oauth_user(
        db, OAuthProvider.GOOGLE, payload["sub"], payload["email"]
    )
    return await auth_service.issue_tokens(db, user)


async def login_with_apple(
    db: AsyncSession, id_token: str, full_name: str | None = None
) -> TokenResponse:
    try:
        payload = await apple_oauth.verify_identity_token(id_token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Apple token verification failed: {exc}",
        ) from exc

    email = payload.get("email")
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Apple account email not available",
        )

    user = await _find_or_create_oauth_user(
        db, OAuthProvider.APPLE, payload["sub"], email
    )
    return await auth_service.issue_tokens(db, user)
