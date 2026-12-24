import uuid
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.enums import (
    AuditAction,
    EntryType,
    NotificationType,
    SystemAccount,
    TransactionType,
)
from app.core.exceptions import NotFoundError
from app.core.permissions import Permission, has_permission
from app.modules.accounts.models import Account
from app.modules.accounts.service import AccountService
from app.modules.audit.service import AuditService
from app.modules.customers.service import CustomerService
from app.modules.ledger.schemas import PostingLine
from app.modules.ledger.service import LedgerService
from app.modules.notifications.service import NotificationService
from app.modules.transactions.idempotency import IdempotencyService, hash_request
from app.modules.transactions.models import IdempotencyKey, Transaction
from app.modules.transactions.repository import TransactionRepository
from app.modules.transactions.schemas import CashOperation, TransferCreate
from app.modules.users.models import User
from app.utils.masking import mask_account_number
from app.utils.money import format_amount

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
        self,
        data: CashOperation,
        user: User,
        idempotency_key: str | None = None,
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
        self,
        data: CashOperation,
        user: User,
        idempotency_key: str | None = None,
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
        self,
        data: TransferCreate,
        user: User,
        idempotency_key: str | None = None,
    ) -> Transaction:
        """Move money: debit the sender, credit the receiver."""

        # Staff can send from any account. Customers only from their own.
        # Anything else is "not found", so nothing is revealed.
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
        self,
        transaction_id: uuid.UUID,
        user: User,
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
        self,
        account_id: uuid.UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Transaction]:
        return self.repo.list_for_account(
            account_id,
            limit=limit,
            offset=offset,
        )

    def _begin(
        self,
        kind: str,
        data: CashOperation | TransferCreate,
        user: User,
        key: str | None,
    ) -> tuple[Transaction | None, IdempotencyKey | None]:
        """Return an earlier result for a retry, or create a new key record."""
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
        """Post the journal, save the transaction and key in ONE commit."""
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

            # Notify the account owners within the same transaction.
            self._notify_parties(
                amount,
                transaction.id,
                source_account_id,
                destination_account_id,
            )

            AuditService(self.db).record(
                _AUDIT_ACTIONS[transaction_type],
                user_id=user.id,
                entity_type="transaction",
                entity_id=transaction.id,
                details={
                    "amount": str(amount),
                    "source_account_id": (
                        str(source_account_id) if source_account_id else None
                    ),
                    "destination_account_id": (
                        str(destination_account_id) if destination_account_id else None
                    ),
                },
            )

            self.db.commit()

        except IntegrityError:
            self.db.rollback()

            if key_info is not None:
                # Another request with the same key won the race.
                existing_id = self.idempotency.find(*key_info)

                if existing_id is not None:
                    return self.get_transaction(existing_id)

            raise

        except Exception:
            # Nothing is saved: no balance change, ledger line, or notification.
            self.db.rollback()
            raise

        self.db.refresh(transaction)
        return transaction

    def _owner_user_id(self, account: Account) -> uuid.UUID | None:
        """Return the login user ID of the account owner, if one exists."""
        customer = CustomerService(self.db).get_customer(account.customer_id)
        return customer.user_id

    def _notify_parties(
        self,
        amount: Decimal,
        transaction_id: uuid.UUID,
        source_account_id: uuid.UUID | None,
        destination_account_id: uuid.UUID | None,
    ) -> None:
        """Notify account owners about incoming and outgoing money."""

        source = (
            self.accounts.get_account(source_account_id) if source_account_id else None
        )

        destination = (
            self.accounts.get_account(destination_account_id)
            if destination_account_id
            else None
        )

        notifications = NotificationService(self.db)
        money = format_amount(amount)

        # Notify the destination account owner.
        if destination is not None:
            owner = self._owner_user_id(destination)

            if owner is not None:
                mine = mask_account_number(destination.account_number)
                balance = format_amount(destination.balance)

                if source is None:
                    title = "Cash deposit"
                    body = f"{money} was deposited to your account {mine}."
                else:
                    title = "Money received"
                    body = (
                        f"You received {money} from account "
                        f"{mask_account_number(source.account_number)} "
                        f"in your account {mine}."
                    )

                notifications.notify_user(
                    owner,
                    NotificationType.MONEY_IN,
                    title,
                    f"{body} New balance: {balance}.",
                    {
                        "link": f"/transactions?account={destination.id}",
                        "transaction_id": str(transaction_id),
                    },
                )

        # Notify the source account owner.
        if source is not None:
            owner = self._owner_user_id(source)

            if owner is not None:
                mine = mask_account_number(source.account_number)
                balance = format_amount(source.balance)

                if destination is None:
                    title = "Cash withdrawal"
                    body = f"{money} was withdrawn from your account {mine}."
                else:
                    title = "Money sent"
                    body = (
                        f"You sent {money} from your account {mine} to account "
                        f"{mask_account_number(destination.account_number)}."
                    )

                notifications.notify_user(
                    owner,
                    NotificationType.MONEY_OUT,
                    title,
                    f"{body} New balance: {balance}.",
                    {
                        "link": f"/transactions?account={source.id}",
                        "transaction_id": str(transaction_id),
                    },
                )
