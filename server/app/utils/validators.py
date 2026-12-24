import re

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128

_COMMON_PASSWORDS = frozenset(
    {
        "12345678",
        "123456789",
        "1234567890",
        "11111111",
        "qwertyuiop",
        "qwerty123",
        "password1",
        "password1!",
        "p@ssw0rd",
        "p@ssword",
        "iloveyou",
        "letmein123",
        "welcome123",
        "admin123",
        "abc12345",
    }
)

# Compared after removing digits, symbols and capitals,
# so "Password123!" is caught as "password".
_COMMON_WORDS = frozenset(
    {"password", "passw", "qwerty", "letmein", "welcome", "iloveyou", "abc"}
)

_CHARACTER_CLASSES = (r"[a-z]", r"[A-Z]", r"\d", r"[^A-Za-z0-9]")


def password_problems(password: str, *, email: str | None = None) -> list[str]:
    """Return what is wrong with a password. An empty list means it is acceptable."""
    problems: list[str] = []

    if len(password) < MIN_PASSWORD_LENGTH:
        problems.append(f"Use at least {MIN_PASSWORD_LENGTH} characters")
    if len(password) > MAX_PASSWORD_LENGTH:
        problems.append(f"Use at most {MAX_PASSWORD_LENGTH} characters")

    classes = sum(bool(re.search(pattern, password)) for pattern in _CHARACTER_CLASSES)
    if classes < 3:
        problems.append(
            "Use at least three of: lowercase, uppercase, digits and symbols"
        )

    lowered = password.lower()
    letters_only = re.sub(r"[^a-z]", "", lowered)
    if lowered in _COMMON_PASSWORDS or letters_only in _COMMON_WORDS:
        problems.append("This password is too common")

    if email:
        name = email.split("@")[0].lower()
        if len(name) >= 4 and name in lowered:
            problems.append("The password must not contain your email name")

    return problems


# Ethiopian mobile numbers: 09XXXXXXXX or 07XXXXXXXX, with or without +251.
_ETHIOPIAN_MOBILE = re.compile(r"(?:\+251|00251|251|0)?([79]\d{8})")


def normalize_phone(value: str) -> str | None:
    """Return "+2519XXXXXXXX", or None if this is not an Ethiopian mobile number."""
    cleaned = re.sub(r"[\s\-().]", "", value)
    match = _ETHIOPIAN_MOBILE.fullmatch(cleaned)
    return f"+251{match.group(1)}" if match else None


def phone_search_digits(text: str) -> str | None:
    """Digits to look for when the search text looks like a (partial) phone number.

    "0911223344", "+251 911 223 344" and "911223344" all give "911223344".
    """
    if not re.fullmatch(r"[+\d\s\-()]+", text):
        return None
    digits = re.sub(r"\D", "", text)
    for prefix in ("00251", "251", "0"):
        if digits.startswith(prefix) and len(digits) > len(prefix):
            digits = digits[len(prefix) :]
            break
    return digits if len(digits) >= 3 else None
