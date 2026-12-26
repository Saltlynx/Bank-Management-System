import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.enums import KYCStatus
from app.utils.validators import normalize_phone

PHONE_HELP = "Enter an Ethiopian mobile number, for example 0911223344"


def _clean_phone(value: str) -> str:
    normalized = normalize_phone(value)
    if normalized is None:
        raise ValueError(PHONE_HELP)
    return normalized


class CustomerCreate(BaseModel):
    user_id: uuid.UUID | None = None
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    date_of_birth: date
    national_id: str = Field(min_length=5, max_length=50)
    phone: str = Field(max_length=30)
    address: str = Field(min_length=1, max_length=500)
    email: EmailStr | None = None

    @field_validator("phone")
    @classmethod
    def phone_must_be_valid(cls, value: str) -> str:
        return _clean_phone(value)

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
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, min_length=1, max_length=500)
    email: EmailStr | None = None

    @field_validator("phone")
    @classmethod
    def phone_must_be_valid(cls, value: str | None) -> str | None:
        return None if value is None else _clean_phone(value)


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
    email: str | None
    kyc_status: KYCStatus
    kyc_submitted_by: uuid.UUID | None
    kyc_reviewed_by: uuid.UUID | None
    kyc_note: str | None
    created_at: datetime


class KYCStatusUpdate(BaseModel):
    kyc_status: KYCStatus
    note: str | None = Field(default=None, max_length=255)


class ActivationResponse(BaseModel):
    message: str
