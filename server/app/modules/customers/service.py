import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.enums import AuditAction, KYCStatus, Role
from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.modules.audit.service import AuditService
from app.modules.customers.models import Customer
from app.modules.customers.repository import CustomerRepository
from app.modules.customers.schemas import CustomerCreate, CustomerUpdate
from app.modules.users.models import User
from app.modules.users.service import UserService


class CustomerService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CustomerRepository(db)

    def create_customer(self, data: CustomerCreate) -> Customer:
        national_id = data.national_id.strip().upper()

        if self.repo.get_by_national_id(national_id):
            raise ConflictError("A customer with this national ID already exists")

        if data.user_id is not None:
            self._check_user_can_be_linked(data.user_id)

        customer = Customer(
            user_id=data.user_id,
            first_name=data.first_name.strip(),
            last_name=data.last_name.strip(),
            date_of_birth=data.date_of_birth,
            national_id=national_id,
            phone=data.phone,
            address=data.address.strip(),
        )

        try:
            self.repo.add(customer)
            self.db.commit()
        except IntegrityError:
            # Two requests at once: the database unique constraints decide.
            self.db.rollback()
            raise ConflictError(
                "Customer already exists or user already linked"
            ) from None

        self.db.refresh(customer)
        return customer

    def get_customer(self, customer_id: uuid.UUID) -> Customer:
        customer = self.repo.get_by_id(customer_id)
        if customer is None:
            raise NotFoundError("Customer not found")
        return customer

    def get_customer_by_user_id(self, user_id: uuid.UUID) -> Customer | None:
        return self.repo.get_by_user_id(user_id)

    def list_customers(
        self, limit: int = 50, offset: int = 0, search: str | None = None
    ) -> list[Customer]:
        term = search.strip() if search else ""
        return self.repo.list(limit=limit, offset=offset, search=term or None)

    def update_customer(self, customer_id: uuid.UUID, data: CustomerUpdate) -> Customer:
        customer = self.get_customer(customer_id)
        changes = data.model_dump(exclude_unset=True, exclude_none=True)

        for field, value in changes.items():
            setattr(customer, field, value.strip() if field != "phone" else value)

        self.db.commit()
        self.db.refresh(customer)
        return customer

    def set_kyc_status(
        self,
        customer_id: uuid.UUID,
        status: KYCStatus,
        acting_user: User | None = None,
    ) -> Customer:
        customer = self.get_customer(customer_id)
        old_status = customer.kyc_status
        customer.kyc_status = status

        AuditService(self.db).record(
            AuditAction.KYC_CHANGED,
            user_id=acting_user.id if acting_user else None,
            entity_type="customer",
            entity_id=customer.id,
            details={"from": str(old_status), "to": str(status)},
        )
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def _check_user_can_be_linked(self, user_id: uuid.UUID) -> None:
        user = UserService(self.db).get_user(user_id)  # raises NotFoundError

        if user.role != Role.CUSTOMER:
            raise AppError("Only users with the customer role can be linked")
        if self.repo.get_by_user_id(user_id):
            raise ConflictError("This user is already linked to a customer")
