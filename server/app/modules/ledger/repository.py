import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import ColumnElement, case, func, select
from sqlalchemy.orm import Session

from app.core.enums import EntryType
from app.modules.ledger.models import LedgerEntry
from app.utils.money import to_money

# A credit adds money to an account and a debit removes it.
_SIGNED_AMOUNT = case(
    (LedgerEntry.entry_type == EntryType.CREDIT, LedgerEntry.amount),
    else_=-LedgerEntry.amount,
)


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
        total = self.db.scalar(
            select(func.coalesce(func.sum(_SIGNED_AMOUNT), 0)).where(
                LedgerEntry.account_id == account_id
            )
        )
        return to_money(Decimal(total or 0))

    def net_before(self, account_id: uuid.UUID, before: datetime) -> Decimal:
        """What the ledger says the account held just before `before`."""
        total = self.db.scalar(
            select(func.coalesce(func.sum(_SIGNED_AMOUNT), 0)).where(
                LedgerEntry.account_id == account_id,
                LedgerEntry.created_at < before,
            )
        )
        return to_money(Decimal(total or 0))

    def totals_between(
        self, account_id: uuid.UUID, start: datetime, end: datetime
    ) -> tuple[Decimal, Decimal, int]:
        """Total credits, total debits and entry count in [start, end)."""
        is_credit = LedgerEntry.entry_type == EntryType.CREDIT
        is_debit = LedgerEntry.entry_type == EntryType.DEBIT
        amount = LedgerEntry.amount

        credits = func.coalesce(func.sum(case((is_credit, amount), else_=0)), 0)
        debits = func.coalesce(func.sum(case((is_debit, amount), else_=0)), 0)

        row = self.db.execute(
            select(credits, debits, func.count(LedgerEntry.id)).where(
                *self._in_period(account_id, start, end)
            )
        ).one()

        credit_total, debit_total, count = row
        return (
            to_money(Decimal(credit_total)),
            to_money(Decimal(debit_total)),
            int(count),
        )

    def list_between(
        self,
        account_id: uuid.UUID,
        start: datetime,
        end: datetime,
        limit: int,
        offset: int,
    ) -> list[LedgerEntry]:
        """Entries in [start, end), oldest first, like a paper statement."""
        query = (
            select(LedgerEntry)
            .where(*self._in_period(account_id, start, end))
            .order_by(LedgerEntry.created_at, LedgerEntry.id)
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(query))

    @staticmethod
    def _in_period(
        account_id: uuid.UUID, start: datetime, end: datetime
    ) -> list[ColumnElement[bool]]:
        return [
            LedgerEntry.account_id == account_id,
            LedgerEntry.created_at >= start,
            LedgerEntry.created_at < end,
        ]
