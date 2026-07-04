from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.core.constants import AttendanceStatus


class AttendanceCreate(BaseModel):
    enrollment_id: UUID
    date: date
    status: AttendanceStatus


class AttendanceBulkCreate(BaseModel):
    course_id: UUID
    date: date
    records: list[dict]  # [{enrollment_id, status}]


class AttendanceRecordCreate(BaseModel):
    enrollment_id: UUID
    status: AttendanceStatus


class AttendanceBulkItem(BaseModel):
    enrollment_id: UUID
    status: AttendanceStatus


class AttendanceBulkRequest(BaseModel):
    course_id: UUID
    date: date
    records: list[AttendanceBulkItem]


class AttendanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    enrollment_id: UUID
    date: date
    status: str
    created_at: datetime
    course_name: str | None = None
    course_code: str | None = None
