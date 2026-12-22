import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from app.modules.ledger.schemas import LedgerEntryRead


class StatementSummary(BaseModel):
    opening_balance: Decimal
    total_credits: Decimal
    total_debits: Decimal
    closing_balance: Decimal
    entry_count: int


class AccountStatement(BaseModel):
    account_id: uuid.UUID
    account_number: str
    date_from: date
    date_to: date
    generated_at: datetime
    summary: StatementSummary
    entries: list[LedgerEntryRead]
