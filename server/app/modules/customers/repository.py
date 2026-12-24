import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.enums import KYCStatus
from app.modules.customers.models import Customer


def _like_pattern(text: str) -> str:
    """Match anywhere in a value. %, _ and \\ are treated as plain characters."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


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

    def list(
        self,
        limit: int,
        offset: int,
        search: str | None = None,
        phone_digits: str | None = None,
        kyc_status: KYCStatus | None = None,
    ) -> list[Customer]:
        query = select(Customer)
        if search:
            pattern = _like_pattern(search)
            full_name = func.concat(Customer.first_name, " ", Customer.last_name)
            conditions = [
                full_name.ilike(pattern, escape="\\"),
                Customer.national_id.ilike(pattern, escape="\\"),
            ]
            if phone_digits:
                phone_pattern = _like_pattern(phone_digits)
                conditions.append(Customer.phone.ilike(phone_pattern, escape="\\"))
            query = query.where(or_(*conditions))
        if kyc_status is not None:
            query = query.where(Customer.kyc_status == kyc_status)

        query = (
            query.order_by(Customer.created_at, Customer.id).limit(limit).offset(offset)
        )
        return list(self.db.scalars(query))

    def add(self, customer: Customer) -> Customer:
        self.db.add(customer)
        self.db.flush()
        return customer
