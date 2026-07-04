from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    email: str
    roll_number: str | None = None
    employee_id: str | None = None
    semester: int | None = None
    avatar_url: str | None = None
    department_id: UUID | None = None
    role: str


class StudentProfileUpdate(BaseModel):
    semester: int | None = Field(default=None, ge=1, le=12)


class AvatarUploadResponse(BaseModel):
    avatar_url: str
