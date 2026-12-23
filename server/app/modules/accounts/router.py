import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.dependencies import CurrentUser, DbSession, require_permission
from app.core.exceptions import NotFoundError
from app.core.middleware import lookup_limiter
from app.core.permissions import Permission
from app.modules.accounts.models import Account
from app.modules.accounts.schemas import (
    AccountCreate,
    AccountLookup,
    AccountRead,
    AccountStatusUpdate,
)
from app.modules.accounts.service import AccountService
from app.modules.customers.service import CustomerService
from app.modules.users.models import User
from app.utils.account_number import is_valid_account_number
from app.utils.pagination import PaginationParams

router = APIRouter(prefix="/accounts", tags=["Accounts"])

CanOpenAccount = Annotated[User, Depends(require_permission(Permission.OPEN_ACCOUNT))]
CanViewAll = Annotated[User, Depends(require_permission(Permission.VIEW_ALL_ACCOUNTS))]
CanManageStatus = Annotated[
    User, Depends(require_permission(Permission.MANAGE_ACCOUNT_STATUS))
]


@router.post("", response_model=AccountRead, status_code=201)
def open_account(data: AccountCreate, db: DbSession, _staff: CanOpenAccount) -> Account:
    return AccountService(db).open_account(data)


@router.get("", response_model=list[AccountRead])
def list_accounts(
    db: DbSession,
    _staff: CanViewAll,
    page: PaginationParams,
) -> list[Account]:
    return AccountService(db).list_accounts(limit=page.limit, offset=page.offset)


# "/me" must be declared BEFORE "/{account_id}", or FastAPI would try to
# read the word "me" as an account ID.
@router.get("/me", response_model=list[AccountRead])
def list_my_accounts(db: DbSession, user: CurrentUser) -> list[Account]:
    customer = CustomerService(db).get_customer_by_user_id(user.id)
    if customer is None:
        return []
    return AccountService(db).list_customer_accounts(customer.id)


@router.get("/customer/{customer_id}", response_model=list[AccountRead])
def list_customer_accounts(
    customer_id: uuid.UUID, db: DbSession, _staff: CanViewAll
) -> list[Account]:
    CustomerService(db).get_customer(customer_id)  # 404 if the customer is unknown
    return AccountService(db).list_customer_accounts(customer_id)


@router.get("/lookup/{account_number}", response_model=AccountLookup)
def lookup_account(account_number: str, db: DbSession, user: CurrentUser) -> Account:
    lookup_limiter.check(str(user.id))
    if not is_valid_account_number(account_number):
        raise NotFoundError("Account not found")
    return AccountService(db).get_account_by_number(account_number)


@router.get("/{account_id}", response_model=AccountRead)
def get_account(account_id: uuid.UUID, db: DbSession, user: CurrentUser) -> Account:
    return AccountService(db).get_account_for_user(account_id, user)


@router.patch("/{account_id}/status", response_model=AccountRead)
def set_account_status(
    account_id: uuid.UUID,
    data: AccountStatusUpdate,
    db: DbSession,
    manager: CanManageStatus,
) -> Account:
    return AccountService(db).set_status(account_id, data.status, acting_user=manager)
