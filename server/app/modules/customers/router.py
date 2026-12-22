import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import CurrentUser, DbSession, require_role
from app.core.enums import Role
from app.core.exceptions import NotFoundError
from app.modules.customers.models import Customer
from app.modules.customers.schemas import (
    CustomerCreate,
    CustomerRead,
    CustomerUpdate,
    KYCStatusUpdate,
)
from app.modules.customers.service import CustomerService
from app.modules.users.models import User

router = APIRouter(prefix="/customers", tags=["Customers"])

StaffUser = Annotated[
    User, Depends(require_role(Role.TELLER, Role.MANAGER, Role.ADMIN))
]
ManagerUser = Annotated[User, Depends(require_role(Role.MANAGER, Role.ADMIN))]


@router.post("", response_model=CustomerRead, status_code=201)
def create_customer(data: CustomerCreate, db: DbSession, _staff: StaffUser) -> Customer:
    return CustomerService(db).create_customer(data)


@router.get("", response_model=list[CustomerRead])
def list_customers(
    db: DbSession,
    _staff: StaffUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Customer]:
    return CustomerService(db).list_customers(limit=limit, offset=offset)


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


@router.patch("/{customer_id}/kyc", response_model=CustomerRead)
def set_kyc_status(
    customer_id: uuid.UUID,
    data: KYCStatusUpdate,
    db: DbSession,
    _manager: ManagerUser,
) -> Customer:
    return CustomerService(db).set_kyc_status(customer_id, data.kyc_status)
