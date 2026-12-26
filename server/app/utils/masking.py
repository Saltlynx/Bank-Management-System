def mask_account_number(number: str) -> str:
    """ "100012345678" becomes "****5678"."""
    return f"****{number[-4:]}" if len(number) > 4 else "****"


def mask_phone(phone: str) -> str:
    """ "+251911223344" becomes "+251*******44"."""
    if len(phone) <= 6:
        return "*" * len(phone)
    return f"{phone[:4]}{'*' * (len(phone) - 6)}{phone[-2:]}"


def mask_name(name: str) -> str:
    """ "Abebe Kebede" becomes "Ab*** Ke***"."""

    def mask_word(word: str) -> str:
        keep = 2 if len(word) > 3 else 1
        return f"{word[:keep]}***"

    return " ".join(mask_word(word) for word in name.split())


def mask_email(email: str) -> str:
    """ "abel@bank.com" becomes "a***@bank.com"."""
    local, _, domain = email.partition("@")
    return f"{local[:1]}***@{domain}" if domain else "***"
