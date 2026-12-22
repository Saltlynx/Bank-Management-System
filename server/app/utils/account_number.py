import secrets
import string

ACCOUNT_NUMBER_LENGTH = 12
_PREFIX = "10"


def _check_digit(payload: str) -> str:
    """Luhn check digit: catches most single-digit typos and swapped digits."""
    total = 0
    for position, char in enumerate(reversed(payload)):
        digit = int(char)
        if position % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return str((10 - total % 10) % 10)


def generate_account_number() -> str:
    """Return a 12-digit number: prefix + random digits + check digit."""
    random_length = ACCOUNT_NUMBER_LENGTH - len(_PREFIX) - 1
    random_part = "".join(secrets.choice(string.digits) for _ in range(random_length))
    payload = _PREFIX + random_part
    return payload + _check_digit(payload)


def is_valid_account_number(number: str) -> bool:
    return (
        len(number) == ACCOUNT_NUMBER_LENGTH
        and number.isascii()
        and number.isdigit()
        and number[-1] == _check_digit(number[:-1])
    )
