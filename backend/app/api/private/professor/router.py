from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RequireProfessor, get_db
from app.schemas.attendance import AttendanceBulkRequest, AttendanceRead
from app.schemas.course import CourseRead
from app.schemas.mark import MarkCreate, MarkRead, MarkUpdate
from app.services import attendance_service, course_service, mark_service

router = APIRouter(tags=["professor"])


@router.get("/courses", response_model=list[CourseRead])
async def list_my_courses(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireProfessor,
):
    return await course_service.list_professor_courses(db, current_user)


@router.post("/attendance", response_model=list[AttendanceRead])
async def mark_attendance(
    data: AttendanceBulkRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireProfessor,
):
    return await attendance_service.mark_attendance_bulk(db, current_user, data)


@router.get("/attendance/course/{course_id}", response_model=list[AttendanceRead])
async def get_course_attendance(
    course_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireProfessor,
):
    return await attendance_service.get_attendance_for_course(db, current_user, course_id)


@router.post("/marks", response_model=MarkRead, status_code=201)
async def create_mark(
    data: MarkCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireProfessor,
):
    return await mark_service.create_mark(db, current_user, data)


@router.patch("/marks/{mark_id}", response_model=MarkRead)
async def update_mark(
    mark_id: UUID,
    data: MarkUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireProfessor,
):
    return await mark_service.update_mark(db, current_user, mark_id, data)


@router.get("/marks/course/{course_id}", response_model=list[MarkRead])
async def get_course_marks(
    course_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: RequireProfessor,
):
    return await mark_service.get_marks_for_course(db, current_user, course_id)
