from app.core.config import get_settings
from app.schemas.health import ServiceStatus

settings = get_settings()


def is_configured() -> bool:
    return bool(settings.apple_client_id and settings.apple_team_id and settings.apple_key_id)


def check_apple_config() -> ServiceStatus:
    if not is_configured():
        return ServiceStatus(status="skipped", detail="Apple OAuth env vars not set")
    return ServiceStatus(status="ok")


async def verify_identity_token(id_token: str) -> dict:
    """Sprint 1: fetch Apple JWKS, verify iss/aud/exp."""
    raise NotImplementedError("Apple OAuth verification — implement in Sprint 1")
