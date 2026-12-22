import uuid
from datetime import datetime
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.enums import EntryType, SystemAccount


class PostingLine(BaseModel):
    """One line of a journal that we want to post."""

    account_id: uuid.UUID | None = None
    system_account: SystemAccount | None = None
    entry_type: EntryType
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)

    @model_validator(mode="after")
    def exactly_one_target(self) -> Self:
        if (self.account_id is None) == (self.system_account is None):
            raise ValueError("Set exactly one of account_id or system_account")
        return self


class LedgerEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    journal_id: uuid.UUID
    account_id: uuid.UUID | None
    system_account: SystemAccount | None
    entry_type: EntryType
    amount: Decimal
    balance_after: Decimal | None
    description: str
    created_at: datetime
