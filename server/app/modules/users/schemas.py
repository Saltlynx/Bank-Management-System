import uuid
from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.core.enums import Role
from app.utils.validators import password_problems


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    role: Role = Role.CUSTOMER

    @model_validator(mode="after")
    def password_must_be_strong(self) -> Self:
        problems = password_problems(self.password, email=str(self.email))
        if problems:
            raise ValueError("; ".join(problems))
        return self


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: Role
    is_active: bool
    created_at: datetime


class UserUpdate(BaseModel):
    """Fields an admin can change. Anything left out stays unchanged."""

    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    role: Role | None = None
    is_active: bool | None = None
