from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.course import Course, Enrollment
from app.models.student import StudentProfile
from app.models.user import User
from app.schemas.course import CourseCreate, CourseUpdate, EnrollmentCreate


async def list_courses(db: AsyncSession) -> list[Course]:
    result = await db.execute(select(Course).options(selectinload(Course.department)))
    return list(result.scalars().all())


async def get_course(db: AsyncSession, course_id: UUID) -> Course:
    result = await db.execute(
        select(Course).options(selectinload(Course.department)).where(Course.id == course_id)
    )
    course = result.scalar_one_or_none()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


async def create_course(db: AsyncSession, data: CourseCreate) -> Course:
    course = Course(**data.model_dump())
    db.add(course)
    await db.commit()
    await db.refresh(course)
    return course


async def update_course(db: AsyncSession, course_id: UUID, data: CourseUpdate) -> Course:
    course = await get_course(db, course_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(course, field, value)
    await db.commit()
    await db.refresh(course)
    return course


async def delete_course(db: AsyncSession, course_id: UUID) -> None:
    course = await get_course(db, course_id)
    await db.delete(course)
    await db.commit()


async def enroll_student(
    db: AsyncSession, course_id: UUID, data: EnrollmentCreate
) -> Enrollment:
    await get_course(db, course_id)
    student_result = await db.execute(
        select(StudentProfile).where(StudentProfile.id == data.student_id)
    )
    if not student_result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Student profile not found")

    enrollment = Enrollment(
        student_id=data.student_id,
        course_id=course_id,
        academic_year=data.academic_year,
    )
    db.add(enrollment)
    await db.commit()
    await db.refresh(enrollment)
    return enrollment


async def unenroll_student(db: AsyncSession, course_id: UUID, enrollment_id: UUID) -> None:
    result = await db.execute(
        select(Enrollment)
        .where(Enrollment.id == enrollment_id)
        .where(Enrollment.course_id == course_id)
    )
    enrollment = result.scalar_one_or_none()
    if not enrollment:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    await db.delete(enrollment)
    await db.commit()


async def list_professor_courses(db: AsyncSession, user: User) -> list[Course]:
    if not user.professor_profile:
        raise HTTPException(status_code=400, detail="Professor profile not found")
    result = await db.execute(
        select(Course)
        .options(selectinload(Course.department))
        .where(Course.professor_id == user.professor_profile.id)
    )
    return list(result.scalars().all())


async def list_student_courses(db: AsyncSession, user: User) -> list[Course]:
    if not user.student_profile:
        raise HTTPException(status_code=400, detail="Student profile not found")
    result = await db.execute(
        select(Course)
        .join(Enrollment, Enrollment.course_id == Course.id)
        .options(selectinload(Course.department))
        .where(Enrollment.student_id == user.student_profile.id)
    )
    return list(result.scalars().unique().all())


async def verify_professor_owns_course(db: AsyncSession, user: User, course_id: UUID) -> Course:
    if not user.professor_profile:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a professor")
    course = await get_course(db, course_id)
    if course.professor_id != user.professor_profile.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your course")
    return course
