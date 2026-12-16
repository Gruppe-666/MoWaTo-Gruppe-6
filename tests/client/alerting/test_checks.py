"""Tests for src/client/checks.py."""

from src.client.alerting.alarm import HARD, OK, SOFT
from src.client.alerting.checks import check_thresholds

THRESHOLDS = {
    "cpu_percent": {"soft_limit": 80, "hard_limit": 95},
    "ram_percent": {"soft_limit": 80, "hard_limit": 95},
    "temperature_celsius": {"soft_limit": 80, "hard_limit": 90},
}


def test_every_value_gets_its_level(tmp_path):
    message = {"cpu_percent": 50.0, "ram_percent": 85.0, "temperature_celsius": 99.0}

    levels = check_thresholds(message, THRESHOLDS, tmp_path / "alarm.log")

    assert levels == {"cpu_percent": OK, "ram_percent": SOFT,
                      "temperature_celsius": HARD}
    log = (tmp_path / "alarm.log").read_text(encoding="utf-8")
    assert "RAM usage" in log
    assert "CPU temperature" in log


def test_missing_temperature_is_skipped(tmp_path):
    message = {"cpu_percent": 10.0, "ram_percent": 10.0, "temperature_celsius": None}

    levels = check_thresholds(message, THRESHOLDS, tmp_path / "alarm.log")

    assert "temperature_celsius" not in levels


def test_email_only_at_the_hard_limit(tmp_path):
    sent = []
    message = {"cpu_percent": 99.0, "ram_percent": 85.0, "temperature_celsius": None}

    check_thresholds(message, THRESHOLDS, tmp_path / "alarm.log",
                     mail_settings={"recipient": "admin@test.local"},
                     mail_sender=lambda text, settings: sent.append(text))

    assert len(sent) == 1
    assert "CPU usage" in sent[0]
