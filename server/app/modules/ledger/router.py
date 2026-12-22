import uuid

from fastapi import APIRouter

from app.core.dependencies import CurrentUser, DbSession
from app.modules.accounts.service import AccountService
from app.modules.ledger.models import LedgerEntry
from app.modules.ledger.schemas import LedgerEntryRead
from app.modules.ledger.service import LedgerService
from app.utils.pagination import PaginationParams

router = APIRouter(prefix="/ledger", tags=["Ledger"])


@router.get("/accounts/{account_id}/entries", response_model=list[LedgerEntryRead])
def list_account_entries(
    account_id: uuid.UUID,
    db: DbSession,
    user: CurrentUser,
    page: PaginationParams,
) -> list[LedgerEntry]:
    # Staff see any account. Customers see only their own (404 otherwise).
    account = AccountService(db).get_account_for_user(account_id, user)
    return LedgerService(db).list_account_entries(
        account.id, limit=page.limit, offset=page.offset
    )
