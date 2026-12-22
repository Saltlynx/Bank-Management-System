import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.customers.models import Customer


class CustomerRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, customer_id: uuid.UUID) -> Customer | None:
        return self.db.get(Customer, customer_id)

    def get_by_national_id(self, national_id: str) -> Customer | None:
        query = select(Customer).where(Customer.national_id == national_id)
        return self.db.scalar(query)

    def get_by_user_id(self, user_id: uuid.UUID) -> Customer | None:
        return self.db.scalar(select(Customer).where(Customer.user_id == user_id))

    def list(self, limit: int, offset: int) -> list[Customer]:
        query = (
            select(Customer)
            .order_by(Customer.created_at, Customer.id)
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(query))

    def add(self, customer: Customer) -> Customer:
        self.db.add(customer)
        self.db.flush()
        return customer
