import getpass
import sys

from pydantic import ValidationError

from app.core.database import SessionLocal
from app.core.enums import Role
from app.core.exceptions import AppError
from app.modules.users.schemas import UserCreate
from app.modules.users.service import UserService


def main() -> None:
    email = input("Admin email: ").strip()
    full_name = input("Full name: ").strip()
    password = getpass.getpass("Password (min 8 characters): ")
    if password != getpass.getpass("Repeat password: "):
        print("Passwords do not match.")
        sys.exit(1)

    try:
        data = UserCreate(
            email=email, full_name=full_name, password=password, role=Role.ADMIN
        )
    except ValidationError as exc:
        print(f"Invalid input:\n{exc}")
        sys.exit(1)

    with SessionLocal() as db:
        try:
            user = UserService(db).create_user(data)
        except AppError as exc:
            print(f"Error: {exc.message}")
            sys.exit(1)
        print(f"Admin created: {user.email}")


if __name__ == "__main__":
    main()
