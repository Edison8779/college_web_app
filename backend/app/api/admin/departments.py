from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RequireAdmin, get_db
from app.schemas.department import DepartmentCreate, DepartmentRead, DepartmentUpdate
from app.services import department_service

router = APIRouter(prefix="/departments", tags=["admin-departments"])


@router.get("", response_model=list[DepartmentRead])
async def list_departments(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    return await department_service.list_departments(db)


@router.get("/{dept_id}", response_model=DepartmentRead)
async def get_department(
    dept_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    return await department_service.get_department(db, dept_id)


@router.post("", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
async def create_department(
    data: DepartmentCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    return await department_service.create_department(db, data)


@router.patch("/{dept_id}", response_model=DepartmentRead)
async def update_department(
    dept_id: UUID,
    data: DepartmentUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    return await department_service.update_department(db, dept_id, data)


@router.delete("/{dept_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_department(
    dept_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    await department_service.delete_department(db, dept_id)
