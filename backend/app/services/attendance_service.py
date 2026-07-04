from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import AttendanceStatus, NotificationType
from app.models.attendance import Attendance
from app.models.course import Enrollment
from app.models.user import User
from app.schemas.attendance import AttendanceBulkRequest, AttendanceRead
from app.services import course_service


def _to_read(record: Attendance) -> AttendanceRead:
    course = record.enrollment.course if record.enrollment else None
    return AttendanceRead(
        id=record.id,
        enrollment_id=record.enrollment_id,
        date=record.date,
        status=record.status,
        created_at=record.created_at,
        course_name=course.name if course else None,
        course_code=course.code if course else None,
    )


async def mark_attendance_bulk(
    db: AsyncSession, user: User, data: AttendanceBulkRequest
) -> list[AttendanceRead]:
    await course_service.verify_professor_owns_course(db, user, data.course_id)
    results = []
    for item in data.records:
        enrollment_result = await db.execute(
            select(Enrollment)
            .options(selectinload(Enrollment.course), selectinload(Enrollment.student))
            .where(Enrollment.id == item.enrollment_id)
            .where(Enrollment.course_id == data.course_id)
        )
        enrollment = enrollment_result.scalar_one_or_none()
        if not enrollment:
            raise HTTPException(status_code=400, detail=f"Invalid enrollment {item.enrollment_id}")

        existing = await db.execute(
            select(Attendance)
            .where(Attendance.enrollment_id == item.enrollment_id)
            .where(Attendance.date == data.date)
        )
        record = existing.scalar_one_or_none()
        if record:
            record.status = item.status.value
        else:
            record = Attendance(
                enrollment_id=item.enrollment_id,
                date=data.date,
                status=item.status.value,
            )
            db.add(record)
        results.append(record)

        if item.status == AttendanceStatus.ABSENT:
            from app.services import notification_service

            student_user_id = enrollment.student.user_id
            await notification_service.notify_user(
                db,
                student_user_id,
                "Attendance Alert",
                f"Marked absent for {enrollment.course.name} on {data.date}",
                NotificationType.ATTENDANCE,
            )

    await db.commit()
    for r in results:
        await db.refresh(r, ["enrollment"])
        if r.enrollment:
            await db.refresh(r.enrollment, ["course"])
    return [_to_read(r) for r in results]


async def get_attendance_for_course(
    db: AsyncSession, user: User, course_id: UUID
) -> list[AttendanceRead]:
    if user.role_name == "professor":
        await course_service.verify_professor_owns_course(db, user, course_id)
    result = await db.execute(
        select(Attendance)
        .join(Enrollment, Enrollment.id == Attendance.enrollment_id)
        .options(selectinload(Attendance.enrollment).selectinload(Enrollment.course))
        .where(Enrollment.course_id == course_id)
    )
    return [_to_read(r) for r in result.scalars().all()]


async def get_my_attendance(db: AsyncSession, user: User) -> list[AttendanceRead]:
    if not user.student_profile:
        raise HTTPException(status_code=400, detail="Student profile not found")
    result = await db.execute(
        select(Attendance)
        .join(Enrollment, Enrollment.id == Attendance.enrollment_id)
        .options(selectinload(Attendance.enrollment).selectinload(Enrollment.course))
        .where(Enrollment.student_id == user.student_profile.id)
    )
    return [_to_read(r) for r in result.scalars().all()]
