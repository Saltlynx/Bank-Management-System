import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.enums import AuditAction, KYCStatus, NotificationType, OtpPurpose, Role
from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.core.permissions import Permission, has_permission
from app.modules.audit.service import AuditService
from app.modules.customers.models import Customer
from app.modules.customers.repository import CustomerRepository
from app.modules.customers.schemas import CustomerCreate, CustomerUpdate
from app.modules.notifications.service import NotificationService
from app.modules.otp.service import OtpService
from app.modules.users.models import User
from app.modules.users.service import UserService
from app.utils.validators import phone_search_digits

# Whoever may verify identities is told about new submissions.
_REVIEWER_ROLES = frozenset(
    role for role in Role if has_permission(role, Permission.VERIFY_KYC)
)
_DECISIONS = (KYCStatus.VERIFIED, KYCStatus.REJECTED)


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
            email=data.email.lower() if data.email else None,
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
        self,
        limit: int = 50,
        offset: int = 0,
        search: str | None = None,
        kyc_status: KYCStatus | None = None,
    ) -> list[Customer]:
        term = search.strip() if search else ""
        return self.repo.list(
            limit=limit,
            offset=offset,
            search=term or None,
            phone_digits=phone_search_digits(term) if term else None,
            kyc_status=kyc_status,
        )

    def update_customer(self, customer_id: uuid.UUID, data: CustomerUpdate) -> Customer:
        customer = self.get_customer(customer_id)
        changes = data.model_dump(exclude_unset=True, exclude_none=True)

        for field, value in changes.items():
            if field == "email":
                value = value.lower()
            elif field != "phone":
                value = value.strip()
            setattr(customer, field, value)

        self.db.commit()
        self.db.refresh(customer)
        return customer

    def prepare_activation(
        self, customer_id: uuid.UUID, acting_user: User
    ) -> tuple[str, str, str]:
        """Create (or reuse) the inactive login and a code. Commits.

        Returns (email, full name, code) for the caller to send.
        """
        customer = self.get_customer(customer_id)
        # Lock the row, so two tellers cannot create two logins at once.
        self.db.refresh(customer, with_for_update=True)

        if not customer.email:
            raise AppError("Add the customer's email address first")
        if customer.kyc_status != KYCStatus.VERIFIED:
            raise AppError("The customer's identity must be verified first")

        users = UserService(self.db)
        name = f"{customer.first_name} {customer.last_name}"

        if customer.user_id is None:
            user = users.create_pending_customer_login(customer.email, name)
            customer.user_id = user.id
        else:
            user = users.get_user(customer.user_id)
            if user.is_active:
                raise ConflictError("This customer already has an online login")
            users.set_email_of_inactive_user(user, customer.email)

        code = OtpService(self.db).issue(user.id, OtpPurpose.ACTIVATION)
        AuditService(self.db).record(
            AuditAction.ACTIVATION_SENT,
            user_id=acting_user.id,
            entity_type="customer",
            entity_id=customer.id,
        )
        self.db.commit()
        return customer.email, name, code

    # ---------- identity verification (KYC) ----------

    def submit_for_verification(
        self, customer_id: uuid.UUID, acting_user: User
    ) -> Customer:
        """A teller asks a manager to verify the customer's identity."""
        customer = self.get_customer(customer_id)
        # Lock the row, so two tellers cannot both submit and notify twice.
        self.db.refresh(customer, with_for_update=True)

        if customer.kyc_status == KYCStatus.SUBMITTED:
            raise ConflictError("This customer is already waiting for verification")
        if customer.kyc_status == KYCStatus.VERIFIED:
            raise AppError("This customer is already verified")

        old_status = customer.kyc_status
        customer.kyc_status = KYCStatus.SUBMITTED
        customer.kyc_submitted_by = acting_user.id
        customer.kyc_reviewed_by = None
        customer.kyc_note = None

        AuditService(self.db).record(
            AuditAction.KYC_CHANGED,
            user_id=acting_user.id,
            entity_type="customer",
            entity_id=customer.id,
            details={"from": str(old_status), "to": str(KYCStatus.SUBMITTED)},
        )
        NotificationService(self.db).notify_roles(
            _REVIEWER_ROLES,
            NotificationType.KYC_SUBMITTED,
            "Verification needed",
            f"{acting_user.full_name} submitted {customer.first_name} "
            f"{customer.last_name} for identity verification.",
            {"link": f"/customers/{customer.id}", "customer_id": str(customer.id)},
            exclude_user_id=acting_user.id,
        )
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def set_kyc_status(
        self,
        customer_id: uuid.UUID,
        status: KYCStatus,
        acting_user: User | None = None,
        note: str | None = None,
    ) -> Customer:
        """A reviewer decides. The teller who submitted the customer is told."""
        if status == KYCStatus.SUBMITTED:
            raise AppError("Use the submit endpoint to send a customer for review")

        customer = self.get_customer(customer_id)
        old_status = customer.kyc_status
        decided = status in _DECISIONS
        reviewer_id = acting_user.id if acting_user else None

        customer.kyc_status = status
        customer.kyc_note = (note.strip() or None) if note else None
        customer.kyc_reviewed_by = reviewer_id if decided else None
        if status == KYCStatus.PENDING:
            customer.kyc_submitted_by = None

        AuditService(self.db).record(
            AuditAction.KYC_CHANGED,
            user_id=reviewer_id,
            entity_type="customer",
            entity_id=customer.id,
            details={"from": str(old_status), "to": str(status)},
        )
        self._notify_submitter(customer, status, reviewer_id)
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def _notify_submitter(
        self, customer: Customer, status: KYCStatus, reviewer_id: uuid.UUID | None
    ) -> None:
        submitter_id = customer.kyc_submitted_by
        if status not in _DECISIONS or submitter_id is None:
            return
        if submitter_id == reviewer_id:
            return  # nobody needs a message about their own decision

        name = f"{customer.first_name} {customer.last_name}"
        approved = status == KYCStatus.VERIFIED
        body = f"{name} was {'verified' if approved else 'rejected'}."
        if customer.kyc_note:
            body += f" Note: {customer.kyc_note}"

        NotificationService(self.db).notify_user(
            submitter_id,
            NotificationType.KYC_APPROVED
            if approved
            else NotificationType.KYC_REJECTED,
            "Customer verified" if approved else "Verification rejected",
            body,
            {"link": f"/customers/{customer.id}", "customer_id": str(customer.id)},
        )

    def _check_user_can_be_linked(self, user_id: uuid.UUID) -> None:
        user = UserService(self.db).get_user(user_id)  # raises NotFoundError

        if user.role != Role.CUSTOMER:
            raise AppError("Only users with the customer role can be linked")
        if self.repo.get_by_user_id(user_id):
            raise ConflictError("This user is already linked to a customer")
