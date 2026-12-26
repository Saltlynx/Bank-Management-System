from fastapi import APIRouter, BackgroundTasks, Depends, Request

from app.core.dependencies import AccessPayload, CurrentUser, DbSession
from app.core.middleware import (
    activate_rate_limit,
    forgot_rate_limit,
    login_rate_limit,
    password_limiter,
    reset_rate_limit,
)
from app.integrations import email as email_sender
from app.modules.auth.schemas import (
    ActivateRequest,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    RefreshRequest,
    ResetPasswordRequest,
    TokenResponse,
)
from app.modules.auth.service import AuthService
from app.modules.otp.messages import password_reset_message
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


@router.post(
    "/forgot-password",
    response_model=ForgotPasswordResponse,
    status_code=202,
    dependencies=[Depends(forgot_rate_limit)],
)
def forgot_password(
    data: ForgotPasswordRequest, db: DbSession, background: BackgroundTasks
) -> ForgotPasswordResponse:
    result = AuthService(db).request_password_reset(data.email)
    if result is not None:
        to, code = result
        subject, body = password_reset_message(code)
        # After the response, so a slow mail server does not make the
        # "registered" case slower than the "unknown" case.
        background.add_task(email_sender.send_email, to, subject, body)
    return ForgotPasswordResponse(
        message="If this email is registered, a code has been sent to it."
    )


@router.post(
    "/reset-password",
    status_code=204,
    dependencies=[Depends(reset_rate_limit)],
)
def reset_password(data: ResetPasswordRequest, db: DbSession) -> None:
    AuthService(db).reset_password(data.email, data.code, data.new_password)


@router.post(
    "/activate",
    status_code=204,
    dependencies=[Depends(activate_rate_limit)],
)
def activate(data: ActivateRequest, db: DbSession) -> None:
    AuthService(db).activate_account(data.email, data.code, data.password)
