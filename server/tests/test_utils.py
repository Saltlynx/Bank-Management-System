from decimal import Decimal

import pytest

from app.utils.account_number import (
    ACCOUNT_NUMBER_LENGTH,
    generate_account_number,
    is_valid_account_number,
)
from app.utils.money import to_money


def test_generated_account_numbers_are_valid() -> None:
    for _ in range(100):
        number = generate_account_number()

        assert len(number) == ACCOUNT_NUMBER_LENGTH
        assert number.startswith("10")
        assert is_valid_account_number(number)


def test_wrong_check_digit_is_invalid() -> None:
    number = generate_account_number()
    wrong = number[:-1] + str((int(number[-1]) + 1) % 10)

    assert is_valid_account_number(wrong) is False


def test_bad_format_is_invalid() -> None:
    assert is_valid_account_number("") is False
    assert is_valid_account_number("123") is False
    assert is_valid_account_number("10abc4567890") is False
    assert is_valid_account_number("1" * 13) is False


def test_to_money_rounds_to_two_places() -> None:
    assert to_money(5) == Decimal("5.00")
    assert to_money("10.456") == Decimal("10.46")
    assert str(to_money("7")) == "7.00"


def test_to_money_rejects_float() -> None:
    with pytest.raises(TypeError):
        to_money(0.1)  # type: ignore[arg-type]
