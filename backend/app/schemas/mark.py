from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MarkCreate(BaseModel):
    enrollment_id: UUID
    exam_type: str = Field(min_length=1, max_length=50)
    score: float = Field(ge=0)
    max_score: float = Field(gt=0)


class MarkUpdate(BaseModel):
    score: float | None = Field(default=None, ge=0)
    max_score: float | None = Field(default=None, gt=0)
    exam_type: str | None = Field(default=None, min_length=1, max_length=50)


class MarkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    enrollment_id: UUID
    exam_type: str
    score: float
    max_score: float
    grade: str | None
    created_at: datetime
    course_name: str | None = None
    course_code: str | None = None
