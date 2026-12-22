import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import hash_password
from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserCreate


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)

    def create_user(self, data: UserCreate) -> User:
        email = data.email.lower()

        if self.repo.get_by_email(email):
            raise ConflictError("Email already registered")

        user = User(
            email=email,
            full_name=data.full_name.strip(),
            password_hash=hash_password(data.password),
            role=data.role,
        )

        try:
            self.repo.add(user)
            self.db.commit()
        except IntegrityError:
            # Two requests with the same email at once: the database wins.
            self.db.rollback()
            raise ConflictError("Email already registered") from None

        self.db.refresh(user)
        return user

    def get_user(self, user_id: uuid.UUID) -> User:
        user = self.repo.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found")
        return user

    def get_user_by_email(self, email: str) -> User | None:
        return self.repo.get_by_email(email.lower())

    def get_active_user(self, user_id: uuid.UUID) -> User | None:
        user = self.repo.get_by_id(user_id)
        if user is None or not user.is_active:
            return None
        return user
