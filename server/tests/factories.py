import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.enums import AccountType, EntryType, KYCStatus, Role, SystemAccount
from app.core.security import create_access_token
from app.modules.accounts.models import Account
from app.modules.accounts.schemas import AccountCreate
from app.modules.accounts.service import AccountService
from app.modules.customers.models import Customer
from app.modules.customers.schemas import CustomerCreate
from app.modules.customers.service import CustomerService
from app.modules.ledger.schemas import PostingLine
from app.modules.ledger.service import LedgerService
from app.modules.users.models import User
from app.modules.users.schemas import UserCreate
from app.modules.users.service import UserService

PASSWORD = "Secret123!"


def create_user(
    db: Session, role: Role = Role.CUSTOMER, email: str | None = None
) -> User:
    """Create a user in the test session. Emails never clash with real data."""
    data = UserCreate(
        email=email or f"{role.value}.test@bank.com",
        full_name="Test User",
        password=PASSWORD,
        role=role,
    )
    return UserService(db).create_user(data)


def auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(str(user.id))
    return {"Authorization": f"Bearer {token}"}


def create_customer(
    db: Session,
    national_id: str = "ET1234567",
    kyc_status: KYCStatus = KYCStatus.VERIFIED,
    user_id: uuid.UUID | None = None,
    email: str | None = None,
) -> Customer:
    """Create a customer in the test session. Verified by default."""
    service = CustomerService(db)
    customer = service.create_customer(
        CustomerCreate(
            user_id=user_id,
            first_name="Abebe",
            last_name="Kebede",
            date_of_birth=date(1990, 5, 17),
            national_id=national_id,
            phone="+251911223344",
            address="Bole, Addis Ababa",
            email=email,
        )
    )
    if kyc_status != KYCStatus.PENDING:
        customer = service.set_kyc_status(customer.id, kyc_status)
    return customer


def create_account(
    db: Session,
    customer_id: uuid.UUID,
    account_type: AccountType = AccountType.SAVINGS,
) -> Account:
    data = AccountCreate(customer_id=customer_id, account_type=account_type)
    return AccountService(db).open_account(data)


def fund_account(db: Session, account: Account, amount: str) -> None:
    """Deposit money through the ledger, the same way real deposits will work."""
    value = Decimal(amount)
    LedgerService(db).post(
        [
            PostingLine(
                system_account=SystemAccount.CASH,
                entry_type=EntryType.DEBIT,
                amount=value,
            ),
            PostingLine(
                account_id=account.id, entry_type=EntryType.CREDIT, amount=value
            ),
        ],
        "Test deposit",
    )
    db.commit()
