import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.enums import AccountStatus, EntryType
from app.core.exceptions import AppError
from app.modules.accounts.models import Account
from app.modules.accounts.service import AccountService
from app.modules.ledger.models import LedgerEntry
from app.modules.ledger.repository import LedgerRepository
from app.modules.ledger.schemas import PostingLine
from app.utils.money import ZERO, to_money


class LedgerService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = LedgerRepository(db)
        self.accounts = AccountService(db)

    def post(self, lines: list[PostingLine], description: str = "") -> uuid.UUID:
        """Post one balanced journal and update the account balances.

        This does NOT commit. The caller commits when the whole business
        operation succeeds, or rolls back if anything fails.
        """
        self._check_balanced(lines)
        locked = self._lock_accounts(lines)

        journal_id = uuid.uuid4()
        entries: list[LedgerEntry] = []

        for line in lines:
            balance_after: Decimal | None = None

            if line.account_id is not None:
                account = locked[line.account_id]
                delta = (
                    line.amount if line.entry_type == EntryType.CREDIT else -line.amount
                )
                self.accounts.adjust_balance(account, delta)
                balance_after = account.balance

            entries.append(
                LedgerEntry(
                    journal_id=journal_id,
                    account_id=line.account_id,
                    system_account=line.system_account,
                    entry_type=line.entry_type,
                    amount=line.amount,
                    balance_after=balance_after,
                    description=description[:255],
                )
            )

        self.repo.add_all(entries)
        return journal_id

    def list_account_entries(
        self, account_id: uuid.UUID, limit: int = 50, offset: int = 0
    ) -> list[LedgerEntry]:
        return self.repo.list_for_account(account_id, limit=limit, offset=offset)

    def list_journal(self, journal_id: uuid.UUID) -> list[LedgerEntry]:
        return self.repo.list_for_journal(journal_id)

    def ledger_balance(self, account_id: uuid.UUID) -> Decimal:
        """Balance computed from the ledger. It must equal Account.balance."""
        return self.repo.net_for_account(account_id)

    def balance_before(self, account_id: uuid.UUID, before: datetime) -> Decimal:
        """Balance computed from the ledger just before a moment in time."""
        return self.repo.net_before(account_id, before)

    def period_totals(
        self, account_id: uuid.UUID, start: datetime, end: datetime
    ) -> tuple[Decimal, Decimal, int]:
        """Total credits, total debits and entry count in [start, end)."""
        return self.repo.totals_between(account_id, start, end)

    def list_entries_between(
        self,
        account_id: uuid.UUID,
        start: datetime,
        end: datetime,
        limit: int = 50,
        offset: int = 0,
    ) -> list[LedgerEntry]:
        return self.repo.list_between(account_id, start, end, limit, offset)

    @staticmethod
    def _check_balanced(lines: list[PostingLine]) -> None:
        if len(lines) < 2:
            raise AppError("A journal needs at least two lines")

        debits = sum(
            (line.amount for line in lines if line.entry_type == EntryType.DEBIT), ZERO
        )
        credits = sum(
            (line.amount for line in lines if line.entry_type == EntryType.CREDIT), ZERO
        )
        if to_money(debits) != to_money(credits):
            raise AppError("Journal is not balanced: debits must equal credits")

    def _lock_accounts(self, lines: list[PostingLine]) -> dict[uuid.UUID, Account]:
        """Lock every involved account, in a fixed order, and check they are active.

        Always locking in the same order stops two opposite transfers
        (A to B and B to A) from waiting on each other forever (a deadlock).
        """
        ids = sorted({line.account_id for line in lines if line.account_id is not None})
        locked: dict[uuid.UUID, Account] = {}

        for account_id in ids:
            account = self.accounts.get_account(account_id, for_update=True)
            if account.status != AccountStatus.ACTIVE:
                raise AppError(f"Account {account.account_number} is {account.status}")
            locked[account_id] = account
        return locked
