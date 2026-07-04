import asyncio
from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import NotificationType
from app.integrations import firebase_client
from app.models.notification import FCMDeviceToken, Notification
from app.models.user import User
from app.schemas.notification import DeviceTokenRegister


async def notify_user(
    db: AsyncSession,
    user_id: UUID,
    title: str,
    message: str,
    notif_type: NotificationType = NotificationType.GENERAL,
) -> Notification:
    notification = Notification(
        user_id=user_id,
        title=title,
        message=message,
        type=notif_type.value,
    )
    db.add(notification)
    await db.flush()

    result = await db.execute(
        select(FCMDeviceToken.token).where(FCMDeviceToken.user_id == user_id)
    )
    tokens = list(result.scalars().all())
    if tokens:
        asyncio.create_task(
            firebase_client.send_push(tokens, title, message, {"type": notif_type.value})
        )

    await db.commit()
    await db.refresh(notification)
    return notification


async def list_notifications(
    db: AsyncSession, user: User, unread_only: bool = False
) -> list[Notification]:
    query = select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        query = query.where(Notification.is_read.is_(False))
    query = query.order_by(Notification.created_at.desc())
    result = await db.execute(query)
    return list(result.scalars().all())


async def mark_read(db: AsyncSession, user: User, notification_id: UUID) -> Notification:
    result = await db.execute(
        select(Notification)
        .where(Notification.id == notification_id)
        .where(Notification.user_id == user.id)
    )
    notification = result.scalar_one_or_none()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    notification.is_read = True
    await db.commit()
    await db.refresh(notification)
    return notification


async def register_device(
    db: AsyncSession, user: User, data: DeviceTokenRegister
) -> FCMDeviceToken:
    result = await db.execute(
        select(FCMDeviceToken).where(FCMDeviceToken.token == data.token)
    )
    existing = result.scalar_one_or_none()
    if existing:
        existing.user_id = user.id
        existing.last_used_at = datetime.now(UTC)
        existing.device_type = data.device_type
        await db.commit()
        await db.refresh(existing)
        return existing

    token = FCMDeviceToken(
        user_id=user.id,
        token=data.token,
        device_type=data.device_type,
        last_used_at=datetime.now(UTC),
    )
    db.add(token)
    await db.commit()
    await db.refresh(token)
    return token


async def unregister_device(db: AsyncSession, user: User, token: str) -> None:
    result = await db.execute(
        select(FCMDeviceToken)
        .where(FCMDeviceToken.token == token)
        .where(FCMDeviceToken.user_id == user.id)
    )
    device = result.scalar_one_or_none()
    if device:
        await db.delete(device)
        await db.commit()
