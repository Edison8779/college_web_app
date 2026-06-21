import redis.asyncio as redis

from app.core.config import get_settings
from app.schemas.health import ServiceStatus

settings = get_settings()


def get_redis() -> redis.Redis:
    return redis.from_url(str(settings.redis_url), decode_responses=True)


async def ping_redis() -> ServiceStatus:
    try:
        client = get_redis()
        await client.ping()
        await client.aclose()
        return ServiceStatus(status="ok")
    except Exception as exc:
        return ServiceStatus(status="error", detail=str(exc))
