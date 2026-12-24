import uuid
from collections.abc import Collection, Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.modules.users.models import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))

    def list_active_by_roles(self, roles: Collection[Role]) -> Sequence[User]:
        query = (
            select(User)
            .where(User.role.in_(roles), User.is_active.is_(True))
            .order_by(User.created_at, User.id)
        )
        return list(self.db.scalars(query))

    def list(self, limit: int, offset: int) -> list[User]:
        # "id" is a tie-breaker so pages never overlap or skip rows.
        query = (
            select(User).order_by(User.created_at, User.id).limit(limit).offset(offset)
        )
        return list(self.db.scalars(query))

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user
