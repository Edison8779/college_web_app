import json

import firebase_admin
from firebase_admin import credentials, messaging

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
    global _firebase_app
    if not is_configured():
        return None
    if _firebase_app is None:
        cred_dict = json.loads(settings.firebase_credentials_json)
        cred = credentials.Certificate(cred_dict)
        _firebase_app = firebase_admin.initialize_app(cred)
    return _firebase_app


async def send_push(tokens: list[str], title: str, body: str, data: dict | None = None) -> None:
    if not tokens or not is_configured():
        return
    get_firebase_app()
    message = messaging.MulticastMessage(
        notification=messaging.Notification(title=title, body=body),
        data={k: str(v) for k, v in (data or {}).items()},
        tokens=tokens,
    )
    try:
        messaging.send_each_for_multicast(message)
    except Exception:
        pass
