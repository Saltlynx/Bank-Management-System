import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header

from app.core.dependencies import CurrentUser, DbSession, require_permission
from app.core.permissions import Permission
from app.modules.accounts.service import AccountService
from app.modules.transactions.models import Transaction
from app.modules.transactions.schemas import (
    CashOperation,
    TransactionRead,
    TransferCreate,
)
from app.modules.transactions.service import TransactionService
from app.modules.users.models import User
from app.utils.pagination import PaginationParams

router = APIRouter(prefix="/transactions", tags=["Transactions"])

CanDeposit = Annotated[User, Depends(require_permission(Permission.DEPOSIT))]
CanWithdraw = Annotated[User, Depends(require_permission(Permission.WITHDRAW))]

# Required on every money-moving request.
IdempotencyKeyHeader = Annotated[str, Header(min_length=8, max_length=255)]


@router.post("/deposit", response_model=TransactionRead, status_code=201)
def deposit(
    data: CashOperation,
    db: DbSession,
    staff: CanDeposit,
    idempotency_key: IdempotencyKeyHeader,
) -> Transaction:
    return TransactionService(db).deposit(data, staff, idempotency_key)


@router.post("/withdraw", response_model=TransactionRead, status_code=201)
def withdraw(
    data: CashOperation,
    db: DbSession,
    staff: CanWithdraw,
    idempotency_key: IdempotencyKeyHeader,
) -> Transaction:
    return TransactionService(db).withdraw(data, staff, idempotency_key)


@router.post("/transfer", response_model=TransactionRead, status_code=201)
def transfer(
    data: TransferCreate,
    db: DbSession,
    user: CurrentUser,
    idempotency_key: IdempotencyKeyHeader,
) -> Transaction:
    return TransactionService(db).transfer(data, user, idempotency_key)


@router.get("/accounts/{account_id}", response_model=list[TransactionRead])
def list_account_transactions(
    account_id: uuid.UUID,
    db: DbSession,
    user: CurrentUser,
    page: PaginationParams,
) -> list[Transaction]:
    account = AccountService(db).get_account_for_user(account_id, user)
    return TransactionService(db).list_account_transactions(
        account.id, limit=page.limit, offset=page.offset
    )


@router.get("/{transaction_id}", response_model=TransactionRead)
def get_transaction(
    transaction_id: uuid.UUID, db: DbSession, user: CurrentUser
) -> Transaction:
    return TransactionService(db).get_transaction_for_user(transaction_id, user)
