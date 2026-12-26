import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base class for all expected application errors."""

    status_code = 400
    code = "bad_request"

    def __init__(self, message: str = "Bad request") -> None:
        self.message = message
        super().__init__(message)


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"

    def __init__(self, message: str = "Not authenticated") -> None:
        super().__init__(message)


class ForbiddenError(AppError):
    status_code = 403
    code = "forbidden"

    def __init__(self, message: str = "Permission denied") -> None:
        super().__init__(message)


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"

    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message)


class ConflictError(AppError):
    status_code = 409
    code = "conflict"

    def __init__(self, message: str = "Resource already exists") -> None:
        super().__init__(message)


class AccountLockedError(AppError):
    status_code = 423
    code = "account_locked"

    def __init__(self, message: str = "Account is temporarily locked") -> None:
        super().__init__(message)


class StepUpRequiredError(AppError):
    status_code = 428
    code = "step_up_required"

    def __init__(self, message: str = "A confirmation code is required") -> None:
        super().__init__(message)


class TooManyRequestsError(AppError):
    status_code = 429
    code = "too_many_requests"

    def __init__(
        self, message: str = "Too many requests, please try again later"
    ) -> None:
        super().__init__(message)


class InsufficientFundsError(AppError):
    status_code = 422
    code = "insufficient_funds"

    def __init__(self, message: str = "Insufficient funds") -> None:
        super().__init__(message)


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}},
    )


async def app_error_handler(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, AppError):
        raise exc
    return _error_response(exc.status_code, exc.code, exc.message)


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    # Log the details for developers, but never send them to the client.
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return _error_response(500, "internal_error", "Internal server error")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)
