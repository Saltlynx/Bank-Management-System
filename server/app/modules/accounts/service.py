import uuid
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.enums import AccountStatus, AuditAction, KYCStatus
from app.core.exceptions import AppError, InsufficientFundsError, NotFoundError
from app.core.permissions import Permission, has_permission
from app.modules.accounts.models import Account
from app.modules.accounts.repository import AccountRepository
from app.modules.accounts.schemas import AccountCreate
from app.modules.audit.service import AuditService
from app.modules.customers.service import CustomerService
from app.modules.users.models import User
from app.utils.account_number import generate_account_number
from app.utils.money import ZERO

MAX_NUMBER_ATTEMPTS = 5

ALLOWED_STATUS_CHANGES: dict[AccountStatus, set[AccountStatus]] = {
    AccountStatus.ACTIVE: {AccountStatus.FROZEN, AccountStatus.CLOSED},
    AccountStatus.FROZEN: {AccountStatus.ACTIVE, AccountStatus.CLOSED},
    AccountStatus.CLOSED: set(),
}


class AccountService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AccountRepository(db)

    def open_account(self, data: AccountCreate) -> Account:
        customer = CustomerService(self.db).get_customer(data.customer_id)
        if customer.kyc_status != KYCStatus.VERIFIED:
            raise AppError(
                "Customer identity must be verified (KYC) before opening an account"
            )

        for _ in range(MAX_NUMBER_ATTEMPTS):
            account = Account(
                customer_id=customer.id,
                account_number=generate_account_number(),
                account_type=data.account_type,
            )
            try:
                with self.db.begin_nested():
                    self.repo.add(account)
            except IntegrityError:
                continue  # account number collision: try another number

            self.db.commit()
            self.db.refresh(account)
            return account

        raise AppError("Could not generate a unique account number, please try again")

    def get_account(
        self, account_id: uuid.UUID, *, for_update: bool = False
    ) -> Account:
        account = self.repo.get_by_id(account_id, for_update=for_update)
        if account is None:
            raise NotFoundError("Account not found")
        return account

    def get_account_by_number(self, account_number: str) -> Account:
        account = self.repo.get_by_account_number(account_number)
        if account is None:
            raise NotFoundError("Account not found")
        return account

    def get_account_for_user(self, account_id: uuid.UUID, user: User) -> Account:
        """Staff can see any account. Customers can see only their own."""
        account = self.get_account(account_id)
        if has_permission(user.role, Permission.VIEW_ALL_ACCOUNTS):
            return account

        customer = CustomerService(self.db).get_customer_by_user_id(user.id)
        if customer is None or customer.id != account.customer_id:
            # "Not found", not "forbidden", so we don't reveal the account exists.
            raise NotFoundError("Account not found")
        return account

    def list_accounts(self, limit: int = 50, offset: int = 0) -> list[Account]:
        return self.repo.list(limit=limit, offset=offset)

    def list_customer_accounts(self, customer_id: uuid.UUID) -> list[Account]:
        return self.repo.list_for_customer(customer_id)

    def set_status(
        self,
        account_id: uuid.UUID,
        new_status: AccountStatus,
        acting_user: User | None = None,
    ) -> Account:
        account = self.get_account(account_id, for_update=True)

        if new_status not in ALLOWED_STATUS_CHANGES[account.status]:
            raise AppError(
                f"Cannot change an account from {account.status} to {new_status}"
            )
        if new_status == AccountStatus.CLOSED and account.balance != ZERO:
            raise AppError(
                "An account must have a zero balance before it can be closed"
            )
        old_status = account.status
        account.status = new_status

        AuditService(self.db).record(
            AuditAction.ACCOUNT_STATUS_CHANGED,
            user_id=acting_user.id if acting_user else None,
            entity_type="account",
            entity_id=account.id,
            details={"from": str(old_status), "to": str(new_status)},
        )
        self.db.commit()
        self.db.refresh(account)
        return account

    def adjust_balance(self, account: Account, delta: Decimal) -> None:
        """Change a balance. The caller must hold the row lock and commit."""
        new_balance = account.balance + delta
        if new_balance < ZERO:
            raise InsufficientFundsError()
        account.balance = new_balance
