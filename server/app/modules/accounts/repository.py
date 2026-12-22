import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.accounts.models import Account


class AccountRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(
        self, account_id: uuid.UUID, *, for_update: bool = False
    ) -> Account | None:
        query = select(Account).where(Account.id == account_id)
        if for_update:
            # Lock the row so nobody changes the balance while we work on it,
            # and reload it so we never act on a stale in-memory value.
            query = query.with_for_update().execution_options(populate_existing=True)
        return self.db.scalar(query)

    def get_by_account_number(self, account_number: str) -> Account | None:
        query = select(Account).where(Account.account_number == account_number)
        return self.db.scalar(query)

    def list_for_customer(self, customer_id: uuid.UUID) -> list[Account]:
        query = (
            select(Account)
            .where(Account.customer_id == customer_id)
            .order_by(Account.created_at, Account.id)
        )
        return list(self.db.scalars(query))

    def list(self, limit: int, offset: int) -> list[Account]:
        query = (
            select(Account)
            .order_by(Account.created_at, Account.id)
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(query))

    def add(self, account: Account) -> Account:
        self.db.add(account)
        self.db.flush()
        return account
