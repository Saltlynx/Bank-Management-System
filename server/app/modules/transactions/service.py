import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.enums import EntryType, SystemAccount, TransactionType
from app.core.exceptions import NotFoundError
from app.modules.ledger.schemas import PostingLine
from app.modules.ledger.service import LedgerService
from app.modules.transactions.models import Transaction
from app.modules.transactions.repository import TransactionRepository
from app.modules.transactions.schemas import CashOperation, TransferCreate
from app.modules.users.models import User


class TransactionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = TransactionRepository(db)
        self.ledger = LedgerService(db)

    def deposit(self, data: CashOperation, user: User) -> Transaction:
        """Cash in: debit the bank's cash, credit the customer's account."""
        lines = [
            PostingLine(
                system_account=SystemAccount.CASH,
                entry_type=EntryType.DEBIT,
                amount=data.amount,
            ),
            PostingLine(
                account_id=data.account_id,
                entry_type=EntryType.CREDIT,
                amount=data.amount,
            ),
        ]
        return self._record(
            TransactionType.DEPOSIT,
            lines,
            data.amount,
            data.description,
            user,
            source_account_id=None,
            destination_account_id=data.account_id,
        )

    def withdraw(self, data: CashOperation, user: User) -> Transaction:
        """Cash out: debit the customer's account, credit the bank's cash."""
        lines = [
            PostingLine(
                account_id=data.account_id,
                entry_type=EntryType.DEBIT,
                amount=data.amount,
            ),
            PostingLine(
                system_account=SystemAccount.CASH,
                entry_type=EntryType.CREDIT,
                amount=data.amount,
            ),
        ]
        return self._record(
            TransactionType.WITHDRAWAL,
            lines,
            data.amount,
            data.description,
            user,
            source_account_id=data.account_id,
            destination_account_id=None,
        )

    def transfer(self, data: TransferCreate, user: User) -> Transaction:
        """Move money: debit the sender, credit the receiver."""
        lines = [
            PostingLine(
                account_id=data.source_account_id,
                entry_type=EntryType.DEBIT,
                amount=data.amount,
            ),
            PostingLine(
                account_id=data.destination_account_id,
                entry_type=EntryType.CREDIT,
                amount=data.amount,
            ),
        ]
        return self._record(
            TransactionType.TRANSFER,
            lines,
            data.amount,
            data.description,
            user,
            source_account_id=data.source_account_id,
            destination_account_id=data.destination_account_id,
        )

    def get_transaction(self, transaction_id: uuid.UUID) -> Transaction:
        transaction = self.repo.get_by_id(transaction_id)
        if transaction is None:
            raise NotFoundError("Transaction not found")
        return transaction

    def list_account_transactions(
        self, account_id: uuid.UUID, limit: int = 50, offset: int = 0
    ) -> list[Transaction]:
        return self.repo.list_for_account(account_id, limit=limit, offset=offset)

    def _record(
        self,
        transaction_type: TransactionType,
        lines: list[PostingLine],
        amount: Decimal,
        description: str,
        user: User,
        *,
        source_account_id: uuid.UUID | None,
        destination_account_id: uuid.UUID | None,
    ) -> Transaction:
        """Post the ledger journal and save the transaction in ONE commit."""
        description = description.strip() or transaction_type.value.capitalize()

        try:
            journal_id = self.ledger.post(lines, description)
            transaction = self.repo.add(
                Transaction(
                    transaction_type=transaction_type,
                    amount=amount,
                    source_account_id=source_account_id,
                    destination_account_id=destination_account_id,
                    journal_id=journal_id,
                    description=description,
                    created_by=user.id,
                )
            )
            self.db.commit()
        except Exception:
            # Nothing is saved: no balance change, no ledger line, no transaction.
            self.db.rollback()
            raise

        self.db.refresh(transaction)
        return transaction
