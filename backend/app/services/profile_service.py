from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.profile import ProfileRead, StudentProfileUpdate


async def get_profile(db: AsyncSession, user: User) -> ProfileRead:
    return ProfileRead(
        id=user.student_profile.id if user.student_profile else user.id,
        user_id=user.id,
        email=user.email,
        roll_number=user.student_profile.roll_number if user.student_profile else None,
        employee_id=user.professor_profile.employee_id if user.professor_profile else None,
        semester=user.student_profile.semester if user.student_profile else None,
        avatar_url=user.student_profile.avatar_url if user.student_profile else None,
        department_id=user.department_id,
        role=user.role_name,
    )


async def update_student_profile(
    db: AsyncSession, user: User, data: StudentProfileUpdate
) -> ProfileRead:
    if not user.student_profile:
        raise HTTPException(status_code=400, detail="Student profile not found")
    if data.semester is not None:
        user.student_profile.semester = data.semester
    await db.commit()
    return await get_profile(db, user)
