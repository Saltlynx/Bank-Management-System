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
