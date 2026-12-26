import secrets
import uuid
from collections.abc import Collection, Sequence

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.enums import AuditAction, Role
from app.core.exceptions import (
    AppError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.core.security import hash_password
from app.modules.audit.service import AuditService
from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserCreate, UserUpdate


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

    def list_users(self, limit: int = 50, offset: int = 0) -> list[User]:
        return self.repo.list(limit=limit, offset=offset)

    def list_active_by_roles(self, roles: Collection[Role]) -> Sequence[User]:
        return self.repo.list_active_by_roles(roles)

    def update_user(
        self, user_id: uuid.UUID, data: UserUpdate, acting_user: User
    ) -> User:
        user = self.get_user(user_id)
        changes = {
            key: value
            for key, value in data.model_dump(exclude_unset=True).items()
            if value is not None
        }

        if user.id == acting_user.id and (
            changes.get("is_active") is False
            or ("role" in changes and changes["role"] != user.role)
        ):
            # Stops an admin from locking themselves out of the system.
            raise ForbiddenError(
                "You cannot deactivate or change the role of your own account"
            )

        if "full_name" in changes:
            user.full_name = changes["full_name"].strip()
        if "role" in changes:
            user.role = changes["role"]
        if "is_active" in changes:
            user.is_active = changes["is_active"]

        AuditService(self.db).record(
            AuditAction.USER_UPDATED,
            user_id=acting_user.id,
            entity_type="user",
            entity_id=user.id,
            details={"changes": {key: str(value) for key, value in changes.items()}},
        )
        self.db.commit()
        self.db.refresh(user)
        return user

    def unlock_user(self, user_id: uuid.UUID, acting_user: User) -> User:
        user = self.get_user(user_id)
        user.failed_login_count = 0
        user.locked_until = None
        AuditService(self.db).record(
            AuditAction.ACCOUNT_UNLOCKED,
            user_id=acting_user.id,
            entity_type="user",
            entity_id=user.id,
        )
        self.db.commit()
        self.db.refresh(user)
        return user

    def create_pending_customer_login(self, email: str, full_name: str) -> User:
        """An inactive login that nobody can use until it is activated.

        It gets a random password nobody knows. Does NOT commit.
        """
        email = email.lower()
        if self.repo.get_by_email(email):
            raise ConflictError("This email is already used by another login")

        user = User(
            email=email,
            full_name=full_name.strip(),
            password_hash=hash_password(secrets.token_urlsafe(32)),
            role=Role.CUSTOMER,
            is_active=False,
        )
        self.repo.add(user)
        self.db.flush()  # gives the user its ID
        return user

    def set_email_of_inactive_user(self, user: User, email: str) -> None:
        """Keep a not-yet-activated login in step with the customer's email."""
        email = email.lower()
        if user.is_active:
            raise AppError("This login is already active")
        if user.email == email:
            return
        if self.repo.get_by_email(email):
            raise ConflictError("This email is already used by another login")
        user.email = email
