import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import get_settings
from app.schemas.health import ServiceStatus

settings = get_settings()


def get_s3_client():
    kwargs = {
        "service_name": "s3",
        "region_name": settings.aws_s3_region,
        "aws_access_key_id": settings.aws_access_key_id,
        "aws_secret_access_key": settings.aws_secret_access_key,
    }
    if settings.aws_endpoint_url:
        kwargs["endpoint_url"] = settings.aws_endpoint_url
    return boto3.client(**kwargs)


async def check_s3_bucket() -> ServiceStatus:
    try:
        client = get_s3_client()
        client.head_bucket(Bucket=settings.aws_s3_bucket)
        return ServiceStatus(status="ok")
    except (ClientError, BotoCoreError) as exc:
        return ServiceStatus(status="error", detail=str(exc))


async def upload_bytes(key: str, content: bytes, content_type: str) -> str:
    client = get_s3_client()
    client.put_object(
        Bucket=settings.aws_s3_bucket,
        Key=key,
        Body=content,
        ContentType=content_type,
    )
    if settings.aws_endpoint_url:
        return f"{settings.aws_endpoint_url}/{settings.aws_s3_bucket}/{key}"
    return f"https://{settings.aws_s3_bucket}.s3.{settings.aws_s3_region}.amazonaws.com/{key}"
