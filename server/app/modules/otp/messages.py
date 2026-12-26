from urllib.parse import quote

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


def activation_message(code: str, name: str, email: str) -> tuple[str, str]:
    link = f"{settings.FRONTEND_URL}/activate?email={quote(email)}"
    subject = f"{settings.BANK_NAME}: activate your online banking"
    body = (
        f"Hello {name},\n\n"
        "Your bank has opened online banking for you.\n"
        f"Your activation code is {code}\n\n"
        f"Open this page, enter the code and choose your own password:\n{link}\n\n"
        f"The code expires in {settings.OTP_TTL_MINUTES} minutes and works once.\n"
        "Never share it with anyone. Bank staff will never ask for it."
    )
    return subject, body


def step_up_message(code: str, amount: str, destination: str) -> tuple[str, str]:
    subject = f"{settings.BANK_NAME}: confirm your transfer"

    body = (
        f"Your code to confirm sending {amount} to account "
        f"{destination} is {code}\n\n"
        f"It expires in {settings.OTP_TTL_MINUTES} minutes "
        "and only works for this transfer.\n"
        "Never share it. If you did not start this transfer, "
        "ignore this email and change your password."
    )

    return subject, body
