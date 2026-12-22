import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import DbSession, require_role
from app.core.enums import Role
from app.modules.users.models import User
from app.modules.users.schemas import UserCreate, UserRead, UserUpdate
from app.modules.users.service import UserService

router = APIRouter(prefix="/users", tags=["Users"])

AdminUser = Annotated[User, Depends(require_role(Role.ADMIN))]


@router.post("", response_model=UserRead, status_code=201)
def create_user(data: UserCreate, db: DbSession, _admin: AdminUser) -> User:
    return UserService(db).create_user(data)


@router.get("", response_model=list[UserRead])
def list_users(
    db: DbSession,
    _admin: AdminUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[User]:
    return UserService(db).list_users(limit=limit, offset=offset)


@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: uuid.UUID, db: DbSession, _admin: AdminUser) -> User:
    return UserService(db).get_user(user_id)


@router.patch("/{user_id}", response_model=UserRead)
def update_user(
    user_id: uuid.UUID, data: UserUpdate, db: DbSession, admin: AdminUser
) -> User:
    return UserService(db).update_user(user_id, data, acting_user=admin)
