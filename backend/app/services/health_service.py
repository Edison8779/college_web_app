from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.integrations.apple_oauth import check_apple_config
from app.integrations.firebase_client import check_firebase_config
from app.integrations.google_oauth import check_google_config
from app.integrations.redis_client import ping_redis
from app.integrations.s3_client import check_s3_bucket
from app.schemas.health import HealthResponse, ServiceStatus

logger = get_logger(__name__)


async def check_health(db: AsyncSession) -> HealthResponse:
    db_status = ServiceStatus(status="ok")
    try:
        await db.execute(text("SELECT 1"))
    except Exception as exc:
        db_status = ServiceStatus(status="error", detail=str(exc))

    redis_status = await ping_redis()
    s3_status = await check_s3_bucket()
    google_status = check_google_config()
    apple_status = check_apple_config()
    firebase_status = check_firebase_config()

    core_ok = all(s.status in ("ok", "skipped") for s in [db_status, redis_status, s3_status])
    overall = "ok" if core_ok else "degraded"

    if overall == "degraded":
        logger.warning(
            "health_check_degraded",
            database=db_status.status,
            redis=redis_status.status,
            s3=s3_status.status,
        )

    return HealthResponse(
        status=overall,
        database=db_status,
        redis=redis_status,
        s3=s3_status,
        google_oauth=google_status,
        apple_oauth=apple_status,
        firebase=firebase_status,
    )
