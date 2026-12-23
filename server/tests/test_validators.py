import pytest

from app.utils.validators import password_problems


def test_strong_password_has_no_problems() -> None:
    assert password_problems("Secret123!") == []


def test_too_short_is_rejected() -> None:
    assert password_problems("Ab1!") != []


def test_too_long_is_rejected() -> None:
    assert password_problems("Aa1!" * 40) != []


@pytest.mark.parametrize("password", ["alllowercase", "ALLUPPERCASE", "12345678"])
def test_one_character_type_is_rejected(password: str) -> None:
    assert password_problems(password) != []


def test_two_character_types_are_rejected() -> None:
    assert password_problems("lowercase123") != []


def test_three_character_types_are_accepted() -> None:
    assert password_problems("Lowercase123") == []


@pytest.mark.parametrize(
    "password", ["Password123!", "Qwerty123!", "P@ssw0rd", "Welcome123"]
)
def test_common_passwords_are_rejected(password: str) -> None:
    assert "This password is too common" in password_problems(password)


def test_password_containing_the_email_name_is_rejected() -> None:
    problems = password_problems("Ana.Bekele1!", email="ana.bekele@bank.com")

    assert "The password must not contain your email name" in problems


def test_short_email_names_are_not_checked() -> None:
    assert password_problems("Zxcv123!ab", email="ab@bank.com") == []
