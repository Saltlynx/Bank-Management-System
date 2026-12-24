from fastapi import APIRouter, Depends, Request

from app.core.dependencies import AccessPayload, CurrentUser, DbSession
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
def login(data: LoginRequest, db: DbSession, request: Request) -> TokenResponse:
    return AuthService(db).login(
        data.email,
        data.password,
        ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(data: RefreshRequest, db: DbSession) -> TokenResponse:
    return AuthService(db).refresh(data.refresh_token)


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser) -> User:
    return user


@router.post("/change-password", status_code=204)
def change_password(
    data: ChangePasswordRequest,
    db: DbSession,
    user: CurrentUser,
    payload: AccessPayload,
) -> None:
    password_limiter.check(str(user.id))
    AuthService(db).change_password(
        user, data.current_password, data.new_password, payload.get("sid")
    )


@router.post("/logout", status_code=204)
def logout(db: DbSession, user: CurrentUser, payload: AccessPayload) -> None:
    AuthService(db).logout(user, payload.get("sid"))


@router.post("/logout-all", status_code=204)
def logout_all(db: DbSession, user: CurrentUser) -> None:
    AuthService(db).logout_all(user)
