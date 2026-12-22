from sqlalchemy.orm import Session

from app.core.enums import Role
from app.core.security import create_access_token
from app.modules.users.models import User
from app.modules.users.schemas import UserCreate
from app.modules.users.service import UserService

PASSWORD = "Secret123!"


def create_user(
    db: Session, role: Role = Role.CUSTOMER, email: str | None = None
) -> User:
    """Create a user in the test session. Emails never clash with real data."""
    data = UserCreate(
        email=email or f"{role.value}.test@bank.com",
        full_name="Test User",
        password=PASSWORD,
        role=role,
    )
    return UserService(db).create_user(data)


def auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(str(user.id))
    return {"Authorization": f"Bearer {token}"}
