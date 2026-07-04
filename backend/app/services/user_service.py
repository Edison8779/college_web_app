from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import UserRole
from app.core.security import hash_password
from app.models.professor import ProfessorProfile
from app.models.student import StudentProfile
from app.models.user import Role, User
from app.schemas.user import UserCreate, UserUpdate


def _user_to_read(user: User) -> dict:
    data = {
        "id": user.id,
        "email": user.email,
        "role": user.role_name,
        "department_id": user.department_id,
        "is_active": user.is_active,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
        "roll_number": None,
        "employee_id": None,
        "semester": None,
    }
    if user.student_profile:
        data["roll_number"] = user.student_profile.roll_number
        data["semester"] = user.student_profile.semester
        data["student_profile_id"] = user.student_profile.id
    if user.professor_profile:
        data["employee_id"] = user.professor_profile.employee_id
        data["professor_profile_id"] = user.professor_profile.id
    return data


async def list_users(db: AsyncSession) -> list[dict]:
    result = await db.execute(
        select(User).options(
            selectinload(User.role),
            selectinload(User.student_profile),
            selectinload(User.professor_profile),
        )
    )
    return [_user_to_read(u) for u in result.scalars().all()]


async def get_user(db: AsyncSession, user_id: UUID) -> dict:
    result = await db.execute(
        select(User)
        .options(
            selectinload(User.role),
            selectinload(User.student_profile),
            selectinload(User.professor_profile),
        )
        .where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return _user_to_read(user)


async def create_user(db: AsyncSession, data: UserCreate) -> dict:
    role_result = await db.execute(select(Role).where(Role.name == data.role))
    role = role_result.scalar_one_or_none()
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role")

    existing = await db.execute(select(User).where(User.email == data.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        role_id=role.id,
        department_id=data.department_id,
        is_active=data.is_active,
    )
    db.add(user)
    await db.flush()

    if data.role == UserRole.STUDENT:
        if not data.roll_number:
            raise HTTPException(status_code=400, detail="roll_number required for students")
        db.add(
            StudentProfile(
                user_id=user.id,
                roll_number=data.roll_number,
                semester=data.semester or 1,
            )
        )
    elif data.role == UserRole.PROFESSOR:
        if not data.employee_id:
            raise HTTPException(status_code=400, detail="employee_id required for professors")
        db.add(ProfessorProfile(user_id=user.id, employee_id=data.employee_id))

    await db.commit()
    return await get_user(db, user.id)


async def update_user(db: AsyncSession, user_id: UUID, data: UserUpdate) -> dict:
    result = await db.execute(
        select(User)
        .options(
            selectinload(User.role),
            selectinload(User.student_profile),
            selectinload(User.professor_profile),
        )
        .where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if data.email is not None:
        user.email = data.email
    if data.department_id is not None:
        user.department_id = data.department_id
    if data.is_active is not None:
        user.is_active = data.is_active
    if data.password is not None:
        user.password_hash = hash_password(data.password)
    if data.role is not None:
        role_result = await db.execute(select(Role).where(Role.name == data.role))
        role = role_result.scalar_one()
        user.role_id = role.id

    if data.semester is not None and user.student_profile:
        user.student_profile.semester = data.semester

    await db.commit()
    return await get_user(db, user.id)


async def delete_user(db: AsyncSession, user_id: UUID) -> None:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    await db.delete(user)
    await db.commit()
