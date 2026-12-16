"""Tests for src/client/output.py."""

import pytest

from src.client.output import format_duration, format_readable


@pytest.mark.parametrize("seconds, text", [
    (59, "0 minutes"),
    (60, "1 minute"),
    (3 * 3600 + 5 * 60, "3 hours, 5 minutes"),
    (86400 + 3600 + 60, "1 day, 1 hour, 1 minute"),
])
def test_format_duration(seconds, text):
    assert format_duration(seconds) == text


def test_negative_duration_is_an_error():
    with pytest.raises(ValueError):
        format_duration(-1)


def test_readable_output_contains_the_main_values(sample_measurements):
    text = format_readable(sample_measurements)

    assert "pc-test" in text
    assert "CPU:         35.0 %" in text
    assert "/data: 85.0 % used" in text
    assert "55.0 °C" in text
    assert "calculator (PID 7): 12.5 %" in text
    assert "anna since" in text
    assert "Battery" not in text


def test_readable_output_without_temperature(sample_measurements):
    sample_measurements["temperature"] = {
        "cpu_celsius": None, "values": [], "hint": "no sensor"}

    assert "unknown (no sensor)" in format_readable(sample_measurements)
