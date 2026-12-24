from app.core.config import settings


def password_reset_message(code: str) -> tuple[str, str]:
    subject = f"{settings.BANK_NAME}: your password reset code"
    body = (
        f"Your password reset code is {code}\n\n"
        f"It expires in {settings.OTP_TTL_MINUTES} minutes and works once.\n\n"
        "Never share this code with anyone. Bank staff will never ask for it.\n"
        "If you did not ask for it, you can ignore this email."
    )
    return subject, body
