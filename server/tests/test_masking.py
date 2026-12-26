from app.utils.masking import mask_account_number, mask_email, mask_name, mask_phone


def test_account_number_shows_only_the_last_four() -> None:
    assert mask_account_number("100012345678") == "****5678"


def test_very_short_account_numbers_are_fully_hidden() -> None:
    assert mask_account_number("123") == "****"


def test_phone_keeps_the_country_code_and_last_two_digits() -> None:
    assert mask_phone("+251911223344") == "+251*******44"


def test_names_keep_one_or_two_letters_per_word() -> None:
    assert mask_name("Abebe Kebede") == "Ab*** Ke***"
    assert mask_name("Ana Li") == "A*** L***"
    assert mask_name("") == ""


def test_email_keeps_the_first_letter_and_the_domain() -> None:
    assert mask_email("abel@bank.com") == "a***@bank.com"
    assert mask_email("nonsense") == "***"
