from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RequireAdmin, get_db
from app.schemas.fee import FeeStructureCreate, FeeStructureRead, FeeStructureUpdate
from app.services import fee_service

router = APIRouter(prefix="/fees", tags=["admin-fees"])


@router.get("", response_model=list[FeeStructureRead])
async def list_fee_structures(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    return await fee_service.list_fee_structures(db)


@router.post("", response_model=FeeStructureRead, status_code=status.HTTP_201_CREATED)
async def create_fee_structure(
    data: FeeStructureCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    return await fee_service.create_fee_structure(db, data)


@router.patch("/{fee_id}", response_model=FeeStructureRead)
async def update_fee_structure(
    fee_id: UUID,
    data: FeeStructureUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    return await fee_service.update_fee_structure(db, fee_id, data)


@router.delete("/{fee_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_fee_structure(
    fee_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    await fee_service.delete_fee_structure(db, fee_id)
