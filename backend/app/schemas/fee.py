from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FeeStructureBase(BaseModel):
    department_id: UUID
    semester: int = Field(ge=1, le=12)
    amount: float = Field(gt=0)
    description: str = Field(min_length=1, max_length=255)
    due_date: date
    academic_year: str = Field(min_length=4, max_length=20)


class FeeStructureCreate(FeeStructureBase):
    pass


class FeeStructureUpdate(BaseModel):
    semester: int | None = Field(default=None, ge=1, le=12)
    amount: float | None = Field(default=None, gt=0)
    description: str | None = Field(default=None, min_length=1, max_length=255)
    due_date: date | None = None
    academic_year: str | None = Field(default=None, min_length=4, max_length=20)


class FeeStructureRead(FeeStructureBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
    updated_at: datetime
    department_name: str | None = None


class PendingFeeRead(BaseModel):
    fee_structure_id: UUID
    description: str
    amount: float
    due_date: date
    academic_year: str
    semester: int
    department_name: str | None = None


class CreateOrderResponse(BaseModel):
    order_id: str
    amount: float
    currency: str = "INR"
    key_id: str
    fee_payment_id: UUID


class VerifyPaymentRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class FeePaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    fee_structure_id: UUID
    amount: float
    status: str
    razorpay_order_id: str | None
    razorpay_payment_id: str | None
    paid_at: datetime | None
    created_at: datetime
    description: str | None = None
