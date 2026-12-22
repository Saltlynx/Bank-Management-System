import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.enums import KYCStatus

PHONE_PATTERN = r"^\+?[0-9]{7,15}$"


class CustomerCreate(BaseModel):
    user_id: uuid.UUID | None = None
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    date_of_birth: date
    national_id: str = Field(min_length=5, max_length=50)
    phone: str = Field(pattern=PHONE_PATTERN)
    address: str = Field(min_length=1, max_length=500)

    @field_validator("date_of_birth")
    @classmethod
    def must_be_adult(cls, value: date) -> date:
        today = date.today()
        had_birthday = (today.month, today.day) >= (value.month, value.day)
        age = today.year - value.year - (0 if had_birthday else 1)
        if age < 18:
            raise ValueError("Customer must be at least 18 years old")
        return value


class CustomerUpdate(BaseModel):
    """Contact details a staff member can change. Omitted fields stay as they are."""

    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    phone: str | None = Field(default=None, pattern=PHONE_PATTERN)
    address: str | None = Field(default=None, min_length=1, max_length=500)


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID | None
    first_name: str
    last_name: str
    date_of_birth: date
    national_id: str
    phone: str
    address: str
    kyc_status: KYCStatus
    created_at: datetime


class KYCStatusUpdate(BaseModel):
    kyc_status: KYCStatus
