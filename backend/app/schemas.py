import uuid
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegisterIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: EmailStr
    full_name: str
    is_admin: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class PaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0, le=1_000_000, description="Amount with max 2 decimals")
    currency: str = Field(default="INR", min_length=3, max_length=3)
    description: str = Field(default="", max_length=255)

    @field_validator("amount")
    @classmethod
    def two_decimals(cls, v: Decimal) -> Decimal:
        q = v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if q != v:
            raise ValueError("amount must have at most 2 decimal places")
        return q

    @field_validator("currency")
    @classmethod
    def upper(cls, v: str) -> str:
        return v.upper()


class LogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    event: str
    from_status: str | None
    to_status: str
    message: str
    created_at: datetime


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    amount: Decimal
    currency: str
    description: str
    status: str
    failure_reason: str | None
    attempt_count: int
    idempotency_key: str | None
    created_at: datetime
    updated_at: datetime


class PaymentDetailOut(PaymentOut):
    logs: list[LogOut] = []


class AdminPaymentOut(PaymentOut):
    user_email: str


class SummaryOut(BaseModel):
    total_transactions: int
    successful: int
    failed: int
    in_progress: int
    total_amount: Decimal  # sum of SUCCESSFUL payments only
