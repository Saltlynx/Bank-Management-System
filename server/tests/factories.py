import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.core.enums import KYCStatus, Role
from app.core.security import create_access_token
from app.modules.customers.models import Customer
from app.modules.customers.schemas import CustomerCreate
from app.modules.customers.service import CustomerService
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
        )
    )
    if kyc_status != KYCStatus.PENDING:
        customer = service.set_kyc_status(customer.id, kyc_status)
    return customer
