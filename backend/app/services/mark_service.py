from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import NotificationType
from app.models.course import Enrollment
from app.models.mark import Mark
from app.models.user import User
from app.schemas.mark import MarkCreate, MarkRead, MarkUpdate
from app.services import course_service


def compute_grade(score: float, max_score: float) -> str:
    pct = (score / max_score) * 100
    if pct >= 90:
        return "A"
    if pct >= 80:
        return "B"
    if pct >= 70:
        return "C"
    if pct >= 60:
        return "D"
    return "F"


def _to_read(mark: Mark) -> MarkRead:
    course = mark.enrollment.course if mark.enrollment else None
    return MarkRead(
        id=mark.id,
        enrollment_id=mark.enrollment_id,
        exam_type=mark.exam_type,
        score=float(mark.score),
        max_score=float(mark.max_score),
        grade=mark.grade,
        created_at=mark.created_at,
        course_name=course.name if course else None,
        course_code=course.code if course else None,
    )


async def create_mark(db: AsyncSession, user: User, data: MarkCreate) -> MarkRead:
    enrollment_result = await db.execute(
        select(Enrollment)
        .options(selectinload(Enrollment.course), selectinload(Enrollment.student))
        .where(Enrollment.id == data.enrollment_id)
    )
    enrollment = enrollment_result.scalar_one_or_none()
    if not enrollment:
        raise HTTPException(status_code=404, detail="Enrollment not found")

    await course_service.verify_professor_owns_course(db, user, enrollment.course_id)

    mark = Mark(
        enrollment_id=data.enrollment_id,
        exam_type=data.exam_type,
        score=data.score,
        max_score=data.max_score,
        grade=compute_grade(data.score, data.max_score),
    )
    db.add(mark)
    await db.commit()
    await db.refresh(mark)

    from app.services import notification_service

    await notification_service.notify_user(
        db,
        enrollment.student.user_id,
        "Mark Published",
        f"Your {enrollment.course.name} {data.exam_type} score: {data.score}/{data.max_score}",
        NotificationType.MARK,
    )

    await db.refresh(mark, ["enrollment"])
    if mark.enrollment:
        await db.refresh(mark.enrollment, ["course"])
    return _to_read(mark)


async def update_mark(
    db: AsyncSession, user: User, mark_id: UUID, data: MarkUpdate
) -> MarkRead:
    result = await db.execute(
        select(Mark)
        .options(selectinload(Mark.enrollment).selectinload(Enrollment.course))
        .where(Mark.id == mark_id)
    )
    mark = result.scalar_one_or_none()
    if not mark:
        raise HTTPException(status_code=404, detail="Mark not found")

    await course_service.verify_professor_owns_course(db, user, mark.enrollment.course_id)

    if data.exam_type is not None:
        mark.exam_type = data.exam_type
    if data.score is not None:
        mark.score = data.score
    if data.max_score is not None:
        mark.max_score = data.max_score
    mark.grade = compute_grade(float(mark.score), float(mark.max_score))
    await db.commit()
    await db.refresh(mark, ["enrollment"])
    if mark.enrollment:
        await db.refresh(mark.enrollment, ["course"])
    return _to_read(mark)


async def get_marks_for_course(db: AsyncSession, user: User, course_id: UUID) -> list[MarkRead]:
    if user.role_name == "professor":
        await course_service.verify_professor_owns_course(db, user, course_id)
    result = await db.execute(
        select(Mark)
        .join(Enrollment, Enrollment.id == Mark.enrollment_id)
        .options(selectinload(Mark.enrollment).selectinload(Enrollment.course))
        .where(Enrollment.course_id == course_id)
    )
    return [_to_read(m) for m in result.scalars().all()]


async def get_my_marks(db: AsyncSession, user: User) -> list[MarkRead]:
    if not user.student_profile:
        raise HTTPException(status_code=400, detail="Student profile not found")
    result = await db.execute(
        select(Mark)
        .join(Enrollment, Enrollment.id == Mark.enrollment_id)
        .options(selectinload(Mark.enrollment).selectinload(Enrollment.course))
        .where(Enrollment.student_id == user.student_profile.id)
    )
    return [_to_read(m) for m in result.scalars().all()]
