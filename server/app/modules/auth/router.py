from fastapi import APIRouter, Depends

from app.core.dependencies import CurrentUser, DbSession
from app.core.middleware import login_rate_limit, password_limiter
from app.modules.auth.schemas import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshRequest,
    TokenResponse,
)
from app.modules.auth.service import AuthService
from app.modules.users.models import User
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(login_rate_limit)],
)
def login(data: LoginRequest, db: DbSession) -> TokenResponse:
    return AuthService(db).login(data.email, data.password)


@router.post("/refresh", response_model=TokenResponse)
def refresh(data: RefreshRequest, db: DbSession) -> TokenResponse:
    return AuthService(db).refresh(data.refresh_token)


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser) -> User:
    return user


@router.post("/change-password", status_code=204)
def change_password(
    data: ChangePasswordRequest, db: DbSession, user: CurrentUser
) -> None:
    password_limiter.check(str(user.id))
    AuthService(db).change_password(user, data.current_password, data.new_password)
