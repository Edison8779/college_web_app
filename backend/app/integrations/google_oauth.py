from app.core.config import get_settings
from app.schemas.health import ServiceStatus

settings = get_settings()


def is_configured() -> bool:
    return bool(settings.google_client_id)


def check_google_config() -> ServiceStatus:
    if not is_configured():
        return ServiceStatus(status="skipped", detail="GOOGLE_CLIENT_ID not set")
    return ServiceStatus(status="ok")


async def verify_id_token(id_token: str) -> dict:
    """Sprint 1: verify with google.oauth2.id_token.verify_oauth2_token."""
    raise NotImplementedError("Google OAuth verification — implement in Sprint 1")
