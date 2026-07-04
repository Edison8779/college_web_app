from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import get_settings

settings = get_settings()


def _get_storage_uri() -> str:
    if settings.rate_limit_storage == "redis" and settings.redis_url:
        return str(settings.redis_url)
    return "memory://"


limiter = Limiter(
    key_func=get_remote_address,
    enabled=settings.rate_limit_enabled,
    storage_uri=_get_storage_uri(),
    default_limits=["100/minute"],
)
