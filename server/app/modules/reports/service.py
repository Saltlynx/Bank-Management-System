import uuid
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.modules.accounts.service import AccountService
from app.modules.ledger.schemas import LedgerEntryRead
from app.modules.ledger.service import LedgerService
from app.modules.reports.schemas import AccountStatement, StatementSummary
from app.modules.users.models import User

MAX_RANGE_DAYS = 366
MIN_YEAR = 2000
MAX_YEAR = 2100


def _day_bounds(date_from: date, date_to: date) -> tuple[datetime, datetime]:
    """Turn two inclusive dates into a UTC range [start, end)."""
    if date_from > date_to:
        raise AppError("date_from must not be after date_to")
    if date_from.year < MIN_YEAR or date_to.year > MAX_YEAR:
        raise AppError(f"Dates must be between {MIN_YEAR} and {MAX_YEAR}")
    if (date_to - date_from).days >= MAX_RANGE_DAYS:
        raise AppError(f"A statement can cover at most {MAX_RANGE_DAYS} days")

    start = datetime.combine(date_from, time.min, tzinfo=UTC)
    end = datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=UTC)
    return start, end


class ReportService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.ledger = LedgerService(db)
        self.accounts = AccountService(db)

    def account_statement(
        self,
        account_id: uuid.UUID,
        user: User,
        date_from: date,
        date_to: date,
        limit: int = 50,
        offset: int = 0,
    ) -> AccountStatement:
        # Staff can see any account. Customers only their own (404 otherwise).
        account = self.accounts.get_account_for_user(account_id, user)
        start, end = _day_bounds(date_from, date_to)

        opening = self.ledger.balance_before(account.id, start)
        total_credits, total_debits, count = self.ledger.period_totals(
            account.id, start, end
        )
        entries = self.ledger.list_entries_between(
            account.id, start, end, limit=limit, offset=offset
        )

        return AccountStatement(
            account_id=account.id,
            account_number=account.account_number,
            date_from=date_from,
            date_to=date_to,
            generated_at=datetime.now(UTC),
            summary=StatementSummary(
                opening_balance=opening,
                total_credits=total_credits,
                total_debits=total_debits,
                closing_balance=opening + total_credits - total_debits,
                entry_count=count,
            ),
            entries=[LedgerEntryRead.model_validate(entry) for entry in entries],
        )
