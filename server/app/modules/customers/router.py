import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query

from app.core.dependencies import CurrentUser, DbSession, require_permission
from app.core.enums import KYCStatus
from app.core.exceptions import NotFoundError
from app.core.permissions import Permission
from app.integrations import email as email_sender
from app.modules.customers.models import Customer
from app.modules.customers.schemas import (
    ActivationResponse,
    CustomerCreate,
    CustomerRead,
    CustomerUpdate,
    KYCStatusUpdate,
)
from app.modules.customers.service import CustomerService
from app.modules.otp.messages import activation_message
from app.modules.users.models import User
from app.utils.masking import mask_email
from app.utils.pagination import PaginationParams

router = APIRouter(prefix="/customers", tags=["Customers"])

StaffUser = Annotated[User, Depends(require_permission(Permission.MANAGE_CUSTOMERS))]
ManagerUser = Annotated[User, Depends(require_permission(Permission.VERIFY_KYC))]


@router.post("", response_model=CustomerRead, status_code=201)
def create_customer(data: CustomerCreate, db: DbSession, _staff: StaffUser) -> Customer:
    return CustomerService(db).create_customer(data)


@router.get("", response_model=list[CustomerRead])
def list_customers(
    db: DbSession,
    _staff: StaffUser,
    page: PaginationParams,
    q: Annotated[str | None, Query(max_length=100)] = None,
    kyc_status: KYCStatus | None = None,
) -> list[Customer]:
    return CustomerService(db).list_customers(
        limit=page.limit, offset=page.offset, search=q, kyc_status=kyc_status
    )


# "/me" must be declared BEFORE "/{customer_id}", or FastAPI would try to
# read the word "me" as a customer ID.
@router.get("/me", response_model=CustomerRead)
def get_my_profile(db: DbSession, user: CurrentUser) -> Customer:
    customer = CustomerService(db).get_customer_by_user_id(user.id)
    if customer is None:
        raise NotFoundError("No customer profile is linked to this user")
    return customer


@router.get("/{customer_id}", response_model=CustomerRead)
def get_customer(customer_id: uuid.UUID, db: DbSession, _staff: StaffUser) -> Customer:
    return CustomerService(db).get_customer(customer_id)


@router.patch("/{customer_id}", response_model=CustomerRead)
def update_customer(
    customer_id: uuid.UUID,
    data: CustomerUpdate,
    db: DbSession,
    _staff: StaffUser,
) -> Customer:
    return CustomerService(db).update_customer(customer_id, data)


@router.post("/{customer_id}/submit-kyc", response_model=CustomerRead)
def submit_for_verification(
    customer_id: uuid.UUID, db: DbSession, staff: StaffUser
) -> Customer:
    return CustomerService(db).submit_for_verification(customer_id, staff)


@router.patch("/{customer_id}/kyc", response_model=CustomerRead)
def set_kyc_status(
    customer_id: uuid.UUID,
    data: KYCStatusUpdate,
    db: DbSession,
    manager: ManagerUser,
) -> Customer:
    return CustomerService(db).set_kyc_status(
        customer_id, data.kyc_status, acting_user=manager, note=data.note
    )


@router.post(
    "/{customer_id}/send-activation",
    response_model=ActivationResponse,
    status_code=202,
)
def send_activation(
    customer_id: uuid.UUID,
    db: DbSession,
    staff: StaffUser,
    background: BackgroundTasks,
) -> ActivationResponse:
    email, name, code = CustomerService(db).prepare_activation(customer_id, staff)
    subject, body = activation_message(code, name, email)
    background.add_task(email_sender.send_email, email, subject, body)
    return ActivationResponse(
        message=f"An activation code was sent to {mask_email(email)}."
    )
