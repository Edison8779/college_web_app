from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.department import Department
from app.schemas.department import DepartmentCreate, DepartmentUpdate


async def list_departments(db: AsyncSession) -> list[Department]:
    result = await db.execute(select(Department))
    return list(result.scalars().all())


async def get_department(db: AsyncSession, dept_id: UUID) -> Department:
    result = await db.execute(select(Department).where(Department.id == dept_id))
    dept = result.scalar_one_or_none()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    return dept


async def create_department(db: AsyncSession, data: DepartmentCreate) -> Department:
    dept = Department(name=data.name, code=data.code)
    db.add(dept)
    await db.commit()
    await db.refresh(dept)
    return dept


async def update_department(
    db: AsyncSession, dept_id: UUID, data: DepartmentUpdate
) -> Department:
    dept = await get_department(db, dept_id)
    if data.name is not None:
        dept.name = data.name
    if data.code is not None:
        dept.code = data.code
    await db.commit()
    await db.refresh(dept)
    return dept


async def delete_department(db: AsyncSession, dept_id: UUID) -> None:
    dept = await get_department(db, dept_id)
    await db.delete(dept)
    await db.commit()
