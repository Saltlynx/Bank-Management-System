from app.integrations import email as email_sender

MAX_SMS_LENGTH = 160


def send_sms(phone: str, message: str) -> None:
    """A fake SMS provider. In development the message lands in Mailpit,
    addressed to "<phone>@sms.local". A real provider would replace this body."""
    email_sender.send_email(f"{phone}@sms.local", "SMS", message[:MAX_SMS_LENGTH])
