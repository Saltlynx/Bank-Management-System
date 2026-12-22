import uuid
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.enums import AuditAction, EntryType, SystemAccount, TransactionType
from app.core.exceptions import NotFoundError
from app.core.permissions import Permission, has_permission
from app.modules.accounts.service import AccountService
from app.modules.audit.service import AuditService
from app.modules.ledger.schemas import PostingLine
from app.modules.ledger.service import LedgerService
from app.modules.transactions.idempotency import IdempotencyService, hash_request
from app.modules.transactions.models import IdempotencyKey, Transaction
from app.modules.transactions.repository import TransactionRepository
from app.modules.transactions.schemas import CashOperation, TransferCreate
from app.modules.users.models import User

_AUDIT_ACTIONS = {
    TransactionType.DEPOSIT: AuditAction.DEPOSIT,
    TransactionType.WITHDRAWAL: AuditAction.WITHDRAWAL,
    TransactionType.TRANSFER: AuditAction.TRANSFER,
}


class TransactionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = TransactionRepository(db)
        self.ledger = LedgerService(db)
        self.accounts = AccountService(db)
        self.idempotency = IdempotencyService(db)

    def deposit(
        self, data: CashOperation, user: User, idempotency_key: str | None = None
    ) -> Transaction:
        """Cash in: debit the bank's cash, credit the customer's account."""
        replay, record = self._begin("deposit", data, user, idempotency_key)
        if replay is not None:
            return replay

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
            idempotency=record,
        )

    def withdraw(
        self, data: CashOperation, user: User, idempotency_key: str | None = None
    ) -> Transaction:
        """Cash out: debit the customer's account, credit the bank's cash."""
        replay, record = self._begin("withdrawal", data, user, idempotency_key)
        if replay is not None:
            return replay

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
            idempotency=record,
        )

    def transfer(
        self, data: TransferCreate, user: User, idempotency_key: str | None = None
    ) -> Transaction:
        """Move money: debit the sender, credit the receiver."""
        # Staff can send from any account. Customers only from their own
        # (anything else is "not found", so nothing is revealed).
        self.accounts.get_account_for_user(data.source_account_id, user)

        replay, record = self._begin("transfer", data, user, idempotency_key)
        if replay is not None:
            return replay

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
            idempotency=record,
        )

    def get_transaction(self, transaction_id: uuid.UUID) -> Transaction:
        transaction = self.repo.get_by_id(transaction_id)
        if transaction is None:
            raise NotFoundError("Transaction not found")
        return transaction

    def get_transaction_for_user(
        self, transaction_id: uuid.UUID, user: User
    ) -> Transaction:
        """Staff see any transaction. Customers see those on their own accounts."""
        transaction = self.get_transaction(transaction_id)
        if has_permission(user.role, Permission.VIEW_ALL_ACCOUNTS):
            return transaction

        for account_id in (
            transaction.source_account_id,
            transaction.destination_account_id,
        ):
            if account_id is None:
                continue
            try:
                self.accounts.get_account_for_user(account_id, user)
            except NotFoundError:
                continue
            return transaction
        raise NotFoundError("Transaction not found")

    def list_account_transactions(
        self, account_id: uuid.UUID, limit: int = 50, offset: int = 0
    ) -> list[Transaction]:
        return self.repo.list_for_account(account_id, limit=limit, offset=offset)

    def _begin(
        self,
        kind: str,
        data: CashOperation | TransferCreate,
        user: User,
        key: str | None,
    ) -> tuple[Transaction | None, IdempotencyKey | None]:
        """Return (earlier result, None) for a retry, or (None, new record)."""
        if key is None:
            return None, None

        request_hash = hash_request(kind, data)
        existing_id = self.idempotency.find(user.id, key, request_hash)
        if existing_id is not None:
            return self.get_transaction(existing_id), None
        return None, self.idempotency.build(user.id, key, request_hash)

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
        idempotency: IdempotencyKey | None = None,
    ) -> Transaction:
        """Post the journal, save the transaction and the key in ONE commit."""
        description = description.strip() or transaction_type.value.capitalize()
        key_info = (
            (idempotency.user_id, idempotency.key, idempotency.request_hash)
            if idempotency is not None
            else None
        )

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
            if idempotency is not None:
                idempotency.transaction_id = transaction.id
                self.db.add(idempotency)
            AuditService(self.db).record(
                _AUDIT_ACTIONS[transaction_type],
                user_id=user.id,
                entity_type="transaction",
                entity_id=transaction.id,
                details={
                    "amount": str(amount),
                    "source_account_id": str(source_account_id)
                    if source_account_id
                    else None,
                    "destination_account_id": str(destination_account_id)
                    if destination_account_id
                    else None,
                },
            )
            self.db.commit()

        except IntegrityError:
            self.db.rollback()
            if key_info is not None:
                # Another request with the same key won the race: return its result.
                existing_id = self.idempotency.find(*key_info)
                if existing_id is not None:
                    return self.get_transaction(existing_id)
            raise
        except Exception:
            # Nothing is saved: no balance change, no ledger line, no key.
            self.db.rollback()
            raise

        self.db.refresh(transaction)
        return transaction
