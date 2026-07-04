from google.auth.transport import requests
from google.oauth2 import id_token as google_id_token

from app.core.config import get_settings
from app.schemas.health import ServiceStatus

settings = get_settings()


def is_configured() -> bool:
    return bool(settings.google_client_id)


def check_google_config() -> ServiceStatus:
    if not is_configured():
        return ServiceStatus(status="skipped", detail="GOOGLE_CLIENT_ID not set")
    return ServiceStatus(status="ok")


async def verify_id_token(token: str) -> dict:
    if not settings.google_client_id:
        raise ValueError("Google OAuth is not configured")
    request = requests.Request()
    payload = google_id_token.verify_oauth2_token(
        token, request, settings.google_client_id
    )
    if not payload.get("email_verified"):
        raise ValueError("Google email not verified")
    return {
        "sub": payload["sub"],
        "email": payload["email"],
        "name": payload.get("name"),
    }
