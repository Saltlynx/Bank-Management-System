from app.integrations.sms import MAX_SMS_LENGTH, send_sms


def test_sms_arrives_as_a_mail_to_the_phone_address(outbox: list) -> None:
    send_sms("+251911223344", "Hello")

    assert outbox == [("+251911223344@sms.local", "SMS", "Hello")]


def test_long_messages_are_cut(outbox: list) -> None:
    send_sms("+251911223344", "x" * 500)

    assert len(outbox[0][2]) == MAX_SMS_LENGTH
