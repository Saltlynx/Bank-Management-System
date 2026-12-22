import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.enums import EntryType, SystemAccount


class LedgerEntry(Base):
    """One line of a journal. Append-only: never updated, never deleted."""

    __tablename__ = "ledger_entries"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_ledger_entries_amount_positive"),
        CheckConstraint(
            "(account_id IS NULL) <> (system_account IS NULL)",
            name="ck_ledger_entries_exactly_one_target",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    journal_id: Mapped[uuid.UUID] = mapped_column(index=True)
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("accounts.id"), index=True, default=None
    )
    system_account: Mapped[SystemAccount | None] = mapped_column(
        Enum(
            SystemAccount,
            native_enum=False,
            length=20,
            values_callable=lambda items: [i.value for i in items],
        ),
        default=None,
    )
    entry_type: Mapped[EntryType] = mapped_column(
        Enum(
            EntryType,
            native_enum=False,
            length=10,
            values_callable=lambda items: [i.value for i in items],
        )
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    balance_after: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), default=None)
    description: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )

    def __repr__(self) -> str:
        return f"<LedgerEntry {self.entry_type} {self.amount}>"
