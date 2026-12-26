import uuid
from datetime import datetime
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.enums import TransactionStatus, TransactionType


class CashOperation(BaseModel):
    """Request body for a deposit or a withdrawal."""

    account_id: uuid.UUID
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    description: str = Field(default="", max_length=255)


class TransferCreate(BaseModel):
    """Request body for a transfer between two accounts."""

    source_account_id: uuid.UUID
    destination_account_id: uuid.UUID
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    description: str = Field(default="", max_length=255)

    @model_validator(mode="after")
    def accounts_must_differ(self) -> Self:
        if self.source_account_id == self.destination_account_id:
            raise ValueError("Source and destination accounts must be different")
        return self


class TransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    transaction_type: TransactionType
    status: TransactionStatus
    amount: Decimal
    source_account_id: uuid.UUID | None
    destination_account_id: uuid.UUID | None
    journal_id: uuid.UUID
    description: str
    created_by: uuid.UUID
    created_at: datetime


class StepUpResponse(BaseModel):
    message: str
