from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RequireAdmin, get_db
from app.schemas.course import (
    CourseCreate,
    CourseRead,
    CourseUpdate,
    EnrollmentCreate,
    EnrollmentRead,
)
from app.services import course_service

router = APIRouter(prefix="/courses", tags=["admin-courses"])


@router.get("", response_model=list[CourseRead])
async def list_courses(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    return await course_service.list_courses(db)


@router.get("/{course_id}", response_model=CourseRead)
async def get_course(
    course_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    return await course_service.get_course(db, course_id)


@router.post("", response_model=CourseRead, status_code=status.HTTP_201_CREATED)
async def create_course(
    data: CourseCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    return await course_service.create_course(db, data)


@router.patch("/{course_id}", response_model=CourseRead)
async def update_course(
    course_id: UUID,
    data: CourseUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    return await course_service.update_course(db, course_id, data)


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_course(
    course_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    await course_service.delete_course(db, course_id)


@router.post("/{course_id}/enrollments", response_model=EnrollmentRead, status_code=201)
async def enroll_student(
    course_id: UUID,
    data: EnrollmentCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    return await course_service.enroll_student(db, course_id, data)


@router.delete("/{course_id}/enrollments/{enrollment_id}", status_code=204)
async def unenroll_student(
    course_id: UUID,
    enrollment_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: RequireAdmin,
):
    await course_service.unenroll_student(db, course_id, enrollment_id)
