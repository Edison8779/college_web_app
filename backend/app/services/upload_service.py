import uuid

from fastapi import HTTPException, UploadFile

from app.core.config import get_settings
from app.integrations import s3_client

settings = get_settings()
MAX_AVATAR_SIZE = 2 * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


async def upload_avatar(file: UploadFile) -> tuple[str, str]:
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only image files are allowed")

    content = await file.read()
    if len(content) > MAX_AVATAR_SIZE:
        raise HTTPException(status_code=400, detail="File too large (max 2MB)")

    public_id = f"avatars/{uuid.uuid4()}"
    ext = file.filename.rsplit(".", 1)[-1] if file.filename and "." in file.filename else "jpg"
    key = f"{public_id}.{ext}"

    if settings.cloudinary_cloud_name and settings.cloudinary_api_key:
        import cloudinary
        import cloudinary.uploader

        cloudinary.config(
            cloud_name=settings.cloudinary_cloud_name,
            api_key=settings.cloudinary_api_key,
            api_secret=settings.cloudinary_api_secret,
        )
        result = cloudinary.uploader.upload(
            content,
            folder="college-portal/avatars",
            public_id=public_id,
            resource_type="image",
        )
        return result["secure_url"], result["public_id"]

    url = await s3_client.upload_bytes(key, content, file.content_type or "image/jpeg")
    return url, key
