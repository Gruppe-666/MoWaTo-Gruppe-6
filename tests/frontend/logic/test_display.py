"""Tests for logic/display.py: values as text, bars, cells, appearance of the levels."""

from datetime import timedelta

from src.common.levels import HARD, OK, SOFT
from src.frontend.logic.display import (
    APPEARANCE,
    NOT_AVAILABLE,
    bar_width,
    build_cell,
    format_age,
    format_duration,
    format_timestamp,
    format_value,
)
from src.frontend.logic.status import NO_DATA, OFFLINE, measurement_status
from tests.frontend.helpers import NOW, measurement

# --- format_timestamp and format_value ---

def test_timestamp_is_formatted_year_first():
    assert format_timestamp(measurement("2026-12-10T09:00:00")) == \
        "2026-12-10 09:00"


def test_without_measurement_it_says_no_data():
    assert format_timestamp(None) == NO_DATA


def test_decimal_number_gets_one_decimal_place():
    assert format_value(95.5, "%") == "95.5 %"


def test_integer_without_decimal_place():
    assert format_value(322, "") == "322"


def test_missing_value_is_not_available_and_not_zero():
    assert format_value(None, "%") == NOT_AVAILABLE


def test_zero_is_a_real_value():
    # 0 is a valid value and must not count as "missing".
    assert format_value(0.0, "%") == "0.0 %"


# --- format_duration and format_age ---

def test_less_than_a_minute_is_just_now():
    assert format_age(NOW - timedelta(seconds=59), NOW) == "just now"


def test_exactly_one_minute():
    assert format_age(NOW - timedelta(minutes=1), NOW) == "1 min ago"


def test_59_minutes_are_still_minutes():
    assert format_age(NOW - timedelta(minutes=59), NOW) == "59 min ago"


def test_60_minutes_are_one_hour():
    assert format_age(NOW - timedelta(minutes=60), NOW) == "1 h ago"


def test_started_hours_are_rounded_down():
    six_hours_five_minutes_ago = NOW - timedelta(hours=6, minutes=5)

    assert format_age(six_hours_five_minutes_ago, NOW) == "6 h ago"


def test_one_day_and_several_days():
    assert format_duration(NOW - timedelta(days=1), NOW) == "1 day"
    assert format_duration(NOW - timedelta(days=3), NOW) == "3 days"


def test_timestamp_in_the_future_is_just_now():
    assert format_age(NOW + timedelta(minutes=10), NOW) == "just now"


# --- bar_width and build_cell ---

def test_bar_for_percent_is_the_value():
    assert bar_width("disk_percent", 72.4) == 72


def test_bar_for_processes_relative_to_the_hard_limit():
    # The hard limit for the process count is 400, so 200 is half.
    assert bar_width("process_count", 200) == 50


def test_bar_is_at_most_full():
    assert bar_width("process_count", 800) == 100


def test_without_thresholds_there_is_no_bar():
    assert bar_width("temperature_celsius", 62.0) is None


def test_without_value_there_is_no_bar():
    assert bar_width("cpu_percent", None) is None


def test_cell_above_the_hard_limit():
    last = measurement(disk_percent=95.5)

    cell = build_cell("disk_percent", last, measurement_status(last))

    assert cell == {
        "text": "95.5 %",
        "missing": False,
        "css_class": "value-hard",
        "symbol": APPEARANCE[HARD]["symbol"],
        "bar": 96,
    }


def test_cell_exactly_at_the_soft_limit_is_ok_without_symbol():
    last = measurement(disk_percent=80.0)

    cell = build_cell("disk_percent", last, measurement_status(last))

    assert cell["css_class"] == "value-ok"
    assert cell["symbol"] == ""


def test_cell_with_missing_value():
    last = measurement(temperature_celsius=None)

    cell = build_cell("temperature_celsius", last, measurement_status(last))

    assert cell["text"] == NOT_AVAILABLE
    assert cell["missing"] is True
    assert cell["bar"] is None


def test_cell_without_measurement():
    cell = build_cell("cpu_percent", None, {})

    assert cell["text"] == NOT_AVAILABLE
    assert cell["css_class"] == "value-unrated"


# --- Appearance of the levels ---

def test_every_level_has_symbol_and_class():
    for level in [OK, SOFT, HARD, OFFLINE, NO_DATA]:
        assert APPEARANCE[level]["symbol"] != ""
        assert APPEARANCE[level]["css_class"].startswith("level-")


def test_levels_can_be_told_apart_without_colour_too():
    # Colour alone is not enough (colour blindness): every level needs a
    # symbol of its own.
    symbols = [entry["symbol"] for entry in APPEARANCE.values()]

    assert len(symbols) == len(set(symbols))
