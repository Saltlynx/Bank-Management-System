import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.modules.transactions.models import Transaction


class TransactionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, transaction: Transaction) -> Transaction:
        self.db.add(transaction)
        self.db.flush()
        return transaction

    def get_by_id(self, transaction_id: uuid.UUID) -> Transaction | None:
        return self.db.get(Transaction, transaction_id)

    def list_for_account(
        self, account_id: uuid.UUID, limit: int, offset: int
    ) -> list[Transaction]:
        query = (
            select(Transaction)
            .where(
                or_(
                    Transaction.source_account_id == account_id,
                    Transaction.destination_account_id == account_id,
                )
            )
            .order_by(Transaction.created_at.desc(), Transaction.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(query))
