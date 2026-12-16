import pytest

from src.client.alerting.alarm import HARD, OK, SOFT, check_alarm, check_value


def test_value_below_soft_limit_is_ok():
    assert check_value(50, 80, 95) == OK


def test_value_between_soft_and_hard_limit_is_soft():
    assert check_value(85, 80, 95) == SOFT


def test_value_above_hard_limit_is_hard():
    assert check_value(99, 80, 95) == HARD


def test_value_exactly_on_soft_limit_is_still_ok():
    assert check_value(80, 80, 95) == OK


def test_soft_limit_above_hard_limit_is_an_error():
    with pytest.raises(ValueError):
        check_value(10, 95, 80)


def test_soft_limit_writes_log_but_no_mail(tmp_path):
    log_file = tmp_path / "alarm.log"
    sent = []

    check_alarm(85, 80, 95, "Disk space", str(log_file),
                {"recipient": "x"}, lambda m, s: sent.append(m))

    assert "Disk space" in log_file.read_text(encoding="utf-8")
    assert sent == []


def test_hard_limit_writes_log_and_sends_mail(tmp_path):
    log_file = tmp_path / "alarm.log"
    sent = []

    check_alarm(99, 80, 95, "Disk space", str(log_file),
                {"recipient": "x"}, lambda m, s: sent.append(m))

    assert len(sent) == 1
    assert "99" in log_file.read_text(encoding="utf-8")


def test_failed_mail_does_not_stop_the_program(tmp_path):
    log_file = tmp_path / "alarm.log"

    def broken_mail_sender(message, settings):
        raise ConnectionRefusedError("Server not reachable")

    level = check_alarm(99, 80, 95, "Disk space", str(log_file),
                        {"recipient": "x"}, broken_mail_sender)

    assert level == HARD
    content = log_file.read_text(encoding="utf-8")
    assert "Email could not be sent" in content
