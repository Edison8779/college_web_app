from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.constants import FeePaymentStatus, NotificationType
from app.integrations import razorpay_client
from app.models.fee import FeePayment, FeeStructure
from app.models.user import User
from app.schemas.fee import (
    CreateOrderResponse,
    FeePaymentRead,
    FeeStructureCreate,
    FeeStructureRead,
    FeeStructureUpdate,
    PendingFeeRead,
    VerifyPaymentRequest,
)
from app.services import notification_service

settings = get_settings()


async def list_fee_structures(db: AsyncSession) -> list[FeeStructureRead]:
    result = await db.execute(
        select(FeeStructure).options(selectinload(FeeStructure.department))
    )
    items = []
    for fs in result.scalars().all():
        items.append(
            FeeStructureRead(
                id=fs.id,
                department_id=fs.department_id,
                semester=fs.semester,
                amount=float(fs.amount),
                description=fs.description,
                due_date=fs.due_date,
                academic_year=fs.academic_year,
                created_at=fs.created_at,
                updated_at=fs.updated_at,
                department_name=fs.department.name if fs.department else None,
            )
        )
    return items


async def create_fee_structure(db: AsyncSession, data: FeeStructureCreate) -> FeeStructureRead:
    fs = FeeStructure(**data.model_dump())
    db.add(fs)
    await db.commit()
    await db.refresh(fs, ["department"])
    return FeeStructureRead(
        id=fs.id,
        department_id=fs.department_id,
        semester=fs.semester,
        amount=float(fs.amount),
        description=fs.description,
        due_date=fs.due_date,
        academic_year=fs.academic_year,
        created_at=fs.created_at,
        updated_at=fs.updated_at,
        department_name=fs.department.name if fs.department else None,
    )


async def update_fee_structure(
    db: AsyncSession, fee_id: UUID, data: FeeStructureUpdate
) -> FeeStructureRead:
    result = await db.execute(
        select(FeeStructure)
        .options(selectinload(FeeStructure.department))
        .where(FeeStructure.id == fee_id)
    )
    fs = result.scalar_one_or_none()
    if not fs:
        raise HTTPException(status_code=404, detail="Fee structure not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(fs, field, value)
    await db.commit()
    await db.refresh(fs, ["department"])
    return FeeStructureRead(
        id=fs.id,
        department_id=fs.department_id,
        semester=fs.semester,
        amount=float(fs.amount),
        description=fs.description,
        due_date=fs.due_date,
        academic_year=fs.academic_year,
        created_at=fs.created_at,
        updated_at=fs.updated_at,
        department_name=fs.department.name if fs.department else None,
    )


async def delete_fee_structure(db: AsyncSession, fee_id: UUID) -> None:
    result = await db.execute(select(FeeStructure).where(FeeStructure.id == fee_id))
    fs = result.scalar_one_or_none()
    if not fs:
        raise HTTPException(status_code=404, detail="Fee structure not found")
    await db.delete(fs)
    await db.commit()


async def get_pending_fees(db: AsyncSession, user: User) -> list[PendingFeeRead]:
    if not user.student_profile:
        raise HTTPException(status_code=400, detail="Student profile not found")

    paid_result = await db.execute(
        select(FeePayment.fee_structure_id).where(
            FeePayment.student_id == user.student_profile.id,
            FeePayment.status == FeePaymentStatus.PAID.value,
        )
    )
    paid_ids = set(paid_result.scalars().all())

    query = select(FeeStructure).options(selectinload(FeeStructure.department))
    if user.department_id:
        query = query.where(FeeStructure.department_id == user.department_id)
    query = query.where(FeeStructure.semester == user.student_profile.semester)

    result = await db.execute(query)
    pending = []
    for fs in result.scalars().all():
        if fs.id not in paid_ids:
            pending.append(
                PendingFeeRead(
                    fee_structure_id=fs.id,
                    description=fs.description,
                    amount=float(fs.amount),
                    due_date=fs.due_date,
                    academic_year=fs.academic_year,
                    semester=fs.semester,
                    department_name=fs.department.name if fs.department else None,
                )
            )
    return pending


async def get_payment_history(db: AsyncSession, user: User) -> list[FeePaymentRead]:
    if not user.student_profile:
        raise HTTPException(status_code=400, detail="Student profile not found")
    result = await db.execute(
        select(FeePayment)
        .options(selectinload(FeePayment.fee_structure))
        .where(FeePayment.student_id == user.student_profile.id)
        .order_by(FeePayment.created_at.desc())
    )
    items = []
    for p in result.scalars().all():
        items.append(
            FeePaymentRead(
                id=p.id,
                fee_structure_id=p.fee_structure_id,
                amount=float(p.amount),
                status=p.status,
                razorpay_order_id=p.razorpay_order_id,
                razorpay_payment_id=p.razorpay_payment_id,
                paid_at=p.paid_at,
                created_at=p.created_at,
                description=p.fee_structure.description if p.fee_structure else None,
            )
        )
    return items


async def create_order(
    db: AsyncSession, user: User, fee_structure_id: UUID
) -> CreateOrderResponse:
    if not user.student_profile:
        raise HTTPException(status_code=400, detail="Student profile not found")
    if not razorpay_client.is_configured():
        raise HTTPException(status_code=503, detail="Payment service not configured")

    result = await db.execute(
        select(FeeStructure).where(FeeStructure.id == fee_structure_id)
    )
    fs = result.scalar_one_or_none()
    if not fs:
        raise HTTPException(status_code=404, detail="Fee structure not found")

    amount_paise = int(float(fs.amount) * 100)
    order = razorpay_client.create_order(amount_paise, receipt=str(fee_structure_id))

    payment = FeePayment(
        student_id=user.student_profile.id,
        fee_structure_id=fee_structure_id,
        razorpay_order_id=order["id"],
        amount=float(fs.amount),
        status=FeePaymentStatus.PENDING.value,
    )
    db.add(payment)
    await db.commit()
    await db.refresh(payment)

    return CreateOrderResponse(
        order_id=order["id"],
        amount=float(fs.amount),
        key_id=settings.razorpay_key_id or "",
        fee_payment_id=payment.id,
    )


async def verify_payment(
    db: AsyncSession, user: User, data: VerifyPaymentRequest
) -> FeePaymentRead:
    if not user.student_profile:
        raise HTTPException(status_code=400, detail="Student profile not found")

    if not razorpay_client.verify_payment_signature(
        data.razorpay_order_id, data.razorpay_payment_id, data.razorpay_signature
    ):
        raise HTTPException(status_code=400, detail="Invalid payment signature")

    result = await db.execute(
        select(FeePayment)
        .options(selectinload(FeePayment.fee_structure))
        .where(FeePayment.razorpay_order_id == data.razorpay_order_id)
        .where(FeePayment.student_id == user.student_profile.id)
    )
    payment = result.scalar_one_or_none()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")

    if payment.status != FeePaymentStatus.PAID.value:
        payment.status = FeePaymentStatus.PAID.value
        payment.razorpay_payment_id = data.razorpay_payment_id
        payment.paid_at = datetime.now(UTC)
        await db.commit()
        await notification_service.notify_user(
            db,
            user.id,
            "Payment Confirmed",
            f"Your payment of ₹{payment.amount} has been confirmed.",
            NotificationType.FEE,
        )

    await db.refresh(payment, ["fee_structure"])
    return FeePaymentRead(
        id=payment.id,
        fee_structure_id=payment.fee_structure_id,
        amount=float(payment.amount),
        status=payment.status,
        razorpay_order_id=payment.razorpay_order_id,
        razorpay_payment_id=payment.razorpay_payment_id,
        paid_at=payment.paid_at,
        created_at=payment.created_at,
        description=payment.fee_structure.description if payment.fee_structure else None,
    )


async def confirm_payment_webhook(
    db: AsyncSession, order_id: str, payment_id: str
) -> None:
    result = await db.execute(
        select(FeePayment)
        .options(selectinload(FeePayment.student))
        .where(FeePayment.razorpay_order_id == order_id)
    )
    payment = result.scalar_one_or_none()
    if not payment or payment.status == FeePaymentStatus.PAID.value:
        return

    payment.status = FeePaymentStatus.PAID.value
    payment.razorpay_payment_id = payment_id
    payment.paid_at = datetime.now(UTC)
    await db.commit()

    student_result = await db.execute(
        select(User).where(User.id == payment.student.user_id)
    )
    student_user = student_result.scalar_one_or_none()
    if student_user:
        await notification_service.notify_user(
            db,
            student_user.id,
            "Payment Confirmed",
            f"Your payment of ₹{payment.amount} has been confirmed.",
            NotificationType.FEE,
        )
