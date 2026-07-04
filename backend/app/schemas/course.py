from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CourseBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    code: str = Field(min_length=1, max_length=20)
    semester: int = Field(ge=1, le=12)
    department_id: UUID
    professor_id: UUID


class CourseCreate(CourseBase):
    pass


class CourseUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    code: str | None = Field(default=None, min_length=1, max_length=20)
    semester: int | None = Field(default=None, ge=1, le=12)
    department_id: UUID | None = None
    professor_id: UUID | None = None


class CourseRead(CourseBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
    updated_at: datetime


class EnrollmentCreate(BaseModel):
    student_id: UUID
    academic_year: str = Field(min_length=4, max_length=20)


class EnrollmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    student_id: UUID
    course_id: UUID
    academic_year: str
    created_at: datetime
