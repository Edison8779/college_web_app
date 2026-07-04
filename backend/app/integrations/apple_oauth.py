import httpx
from jose import jwt

from app.core.config import get_settings
from app.schemas.health import ServiceStatus

settings = get_settings()
APPLE_JWKS_URL = "https://appleid.apple.com/auth/keys"
APPLE_ISSUER = "https://appleid.apple.com"


def is_configured() -> bool:
    return bool(settings.apple_client_id)


def check_apple_config() -> ServiceStatus:
    if not is_configured():
        return ServiceStatus(status="skipped", detail="APPLE_CLIENT_ID not set")
    return ServiceStatus(status="ok")


async def _get_apple_public_keys() -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.get(APPLE_JWKS_URL, timeout=10.0)
        response.raise_for_status()
        return response.json()


async def verify_identity_token(id_token: str) -> dict:
    if not settings.apple_client_id:
        raise ValueError("Apple OAuth is not configured")

    header = jwt.get_unverified_header(id_token)
    jwks = await _get_apple_public_keys()
    key = next((k for k in jwks["keys"] if k["kid"] == header.get("kid")), None)
    if key is None:
        raise ValueError("Apple public key not found")

    payload = jwt.decode(
        id_token,
        key,
        algorithms=[header.get("alg", "RS256")],
        audience=settings.apple_client_id,
        issuer=APPLE_ISSUER,
    )
    return {
        "sub": payload["sub"],
        "email": payload.get("email"),
    }
