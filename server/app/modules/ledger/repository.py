import uuid
from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.enums import EntryType
from app.modules.ledger.models import LedgerEntry
from app.utils.money import to_money


class LedgerRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add_all(self, entries: list[LedgerEntry]) -> None:
        self.db.add_all(entries)
        self.db.flush()

    def list_for_account(
        self, account_id: uuid.UUID, limit: int, offset: int
    ) -> list[LedgerEntry]:
        query = (
            select(LedgerEntry)
            .where(LedgerEntry.account_id == account_id)
            .order_by(LedgerEntry.created_at.desc(), LedgerEntry.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(query))

    def list_for_journal(self, journal_id: uuid.UUID) -> list[LedgerEntry]:
        query = (
            select(LedgerEntry)
            .where(LedgerEntry.journal_id == journal_id)
            .order_by(LedgerEntry.created_at, LedgerEntry.id)
        )
        return list(self.db.scalars(query))

    def net_for_account(self, account_id: uuid.UUID) -> Decimal:
        """Credits minus debits for one account: what the ledger says it holds."""
        signed = case(
            (LedgerEntry.entry_type == EntryType.CREDIT, LedgerEntry.amount),
            else_=-LedgerEntry.amount,
        )
        total = self.db.scalar(
            select(func.coalesce(func.sum(signed), 0)).where(
                LedgerEntry.account_id == account_id
            )
        )
        return to_money(Decimal(total or 0))
