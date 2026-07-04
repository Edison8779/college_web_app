from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RequireStudent, get_db
from app.schemas.attendance import AttendanceRead
from app.schemas.course import CourseRead
from app.schemas.fee import (
    CreateOrderResponse,
    FeePaymentRead,
    PendingFeeRead,
    VerifyPaymentRequest,
)
from app.schemas.mark import MarkRead
from app.schemas.notification import DeviceTokenRegister, DeviceTokenUnregister, NotificationRead
from app.schemas.profile import AvatarUploadResponse, ProfileRead, StudentProfileUpdate
from app.services import (
    attendance_service,
    course_service,
    fee_service,
    mark_service,
    notification_service,
    profile_service,
    upload_service,
)

router = APIRouter(tags=["student"])


@router.get("/courses", response_model=list[CourseRead])
async def list_enrolled_courses(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
):
    return await course_service.list_student_courses(db, current_user)


@router.get("/attendance", response_model=list[AttendanceRead])
async def get_my_attendance(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
):
    return await attendance_service.get_my_attendance(db, current_user)


@router.get("/marks", response_model=list[MarkRead])
async def get_my_marks(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
):
    return await mark_service.get_my_marks(db, current_user)


@router.get("/profile", response_model=ProfileRead)
async def get_profile(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
):
    return await profile_service.get_profile(db, current_user)


@router.patch("/profile", response_model=ProfileRead)
async def update_profile(
    data: StudentProfileUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
):
    return await profile_service.update_student_profile(db, current_user, data)


@router.post("/uploads/avatar", response_model=AvatarUploadResponse)
async def upload_avatar(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
    file: UploadFile = File(...),
):
    url, public_id = await upload_service.upload_avatar(file)
    if current_user.student_profile:
        current_user.student_profile.avatar_url = url
        current_user.student_profile.avatar_public_id = public_id
        await db.commit()
    return AvatarUploadResponse(avatar_url=url)


@router.get("/fees/pending", response_model=list[PendingFeeRead])
async def get_pending_fees(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
):
    return await fee_service.get_pending_fees(db, current_user)


@router.get("/fees/history", response_model=list[FeePaymentRead])
async def get_payment_history(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
):
    return await fee_service.get_payment_history(db, current_user)


@router.post("/fees/{fee_structure_id}/create-order", response_model=CreateOrderResponse)
async def create_fee_order(
    fee_structure_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
):
    return await fee_service.create_order(db, current_user, fee_structure_id)


@router.post("/fees/verify", response_model=FeePaymentRead)
async def verify_fee_payment(
    data: VerifyPaymentRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
):
    return await fee_service.verify_payment(db, current_user, data)


@router.get("/notifications", response_model=list[NotificationRead])
async def list_notifications(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
    unread_only: bool = False,
):
    return await notification_service.list_notifications(db, current_user, unread_only)


@router.patch("/notifications/{notification_id}/read", response_model=NotificationRead)
async def mark_notification_read(
    notification_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
):
    return await notification_service.mark_read(db, current_user, notification_id)


@router.post("/notifications/devices", status_code=201)
async def register_device(
    data: DeviceTokenRegister,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
):
    await notification_service.register_device(db, current_user, data)
    return {"status": "registered"}


@router.delete("/notifications/devices", status_code=204)
async def unregister_device(
    data: DeviceTokenUnregister,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireStudent,
):
    await notification_service.unregister_device(db, current_user, data.token)
