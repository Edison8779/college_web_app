import json

from app.core.config import get_settings
from app.schemas.health import ServiceStatus

settings = get_settings()
_firebase_app = None


def is_configured() -> bool:
    return bool(settings.firebase_credentials_json)


def check_firebase_config() -> ServiceStatus:
    if not is_configured():
        return ServiceStatus(status="skipped", detail="FIREBASE_CREDENTIALS_JSON not set")
    try:
        json.loads(settings.firebase_credentials_json)
        return ServiceStatus(status="ok")
    except json.JSONDecodeError as exc:
        return ServiceStatus(status="error", detail=str(exc))


def get_firebase_app():
    """Sprint 5: firebase_admin.initialize_app(credential=...)"""
    global _firebase_app
    if not is_configured():
        return None
    raise NotImplementedError("Firebase init — implement in Sprint 5")


async def send_push(tokens: list[str], title: str, body: str, data: dict | None = None) -> None:
    """Sprint 5: messaging.send_multicast via Firebase Admin SDK."""
    if not tokens or not is_configured():
        return
    raise NotImplementedError("FCM send — implement in Sprint 5")
