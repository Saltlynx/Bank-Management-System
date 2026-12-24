import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.dependencies import DbSession, require_permission
from app.core.permissions import Permission
from app.modules.users.models import User
from app.modules.users.schemas import UserCreate, UserRead, UserUpdate
from app.modules.users.service import UserService
from app.utils.pagination import PaginationParams

router = APIRouter(prefix="/users", tags=["Users"])

AdminUser = Annotated[User, Depends(require_permission(Permission.MANAGE_USERS))]


@router.post("", response_model=UserRead, status_code=201)
def create_user(data: UserCreate, db: DbSession, _admin: AdminUser) -> User:
    return UserService(db).create_user(data)


@router.get("", response_model=list[UserRead])
def list_users(
    db: DbSession,
    _admin: AdminUser,
    page: PaginationParams,
) -> list[User]:
    return UserService(db).list_users(limit=page.limit, offset=page.offset)


@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: uuid.UUID, db: DbSession, _admin: AdminUser) -> User:
    return UserService(db).get_user(user_id)


@router.patch("/{user_id}", response_model=UserRead)
def update_user(
    user_id: uuid.UUID, data: UserUpdate, db: DbSession, admin: AdminUser
) -> User:
    return UserService(db).update_user(user_id, data, acting_user=admin)


@router.post("/{user_id}/unlock", response_model=UserRead)
def unlock_user(user_id: uuid.UUID, db: DbSession, admin: AdminUser) -> User:
    return UserService(db).unlock_user(user_id, admin)
