import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.core.enums import AccountStatus, AccountType


class AccountCreate(BaseModel):
    customer_id: uuid.UUID
    account_type: AccountType


class AccountRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    customer_id: uuid.UUID
    account_number: str
    account_type: AccountType
    status: AccountStatus
    balance: Decimal
    created_at: datetime


class AccountStatusUpdate(BaseModel):
    status: AccountStatus


class AccountLookup(BaseModel):
    """The minimum needed to send money to an account. Nothing else is exposed."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    account_number: str
