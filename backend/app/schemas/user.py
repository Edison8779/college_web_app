from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.constants import UserRole


class UserBase(BaseModel):
    email: EmailStr
    role: UserRole
    department_id: UUID | None = None
    is_active: bool = True


class UserCreate(UserBase):
    password: str = Field(min_length=6)
    roll_number: str | None = None
    employee_id: str | None = None
    semester: int | None = None


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    role: UserRole | None = None
    department_id: UUID | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=6)
    roll_number: str | None = None
    employee_id: str | None = None
    semester: int | None = None


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    role: str
    department_id: UUID | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    roll_number: str | None = None
    employee_id: str | None = None
    semester: int | None = None
    student_profile_id: UUID | None = None
    professor_profile_id: UUID | None = None
