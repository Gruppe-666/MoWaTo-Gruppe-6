"""Tests for src/frontend/status.py."""

from datetime import datetime, timedelta

from src.common.levels import HARD, OK, SOFT
from src.frontend.data.datasource import MockDataSource
from src.frontend.logic.status import (
    NO_DATA,
    OFFLINE,
    client_status,
    display_level,
    is_offline,
    measurement_problems,
    measurement_status,
)

# A fixed "current time" for all tests, so that they always give the same result.
NOW = datetime(2026, 12, 10, 9, 5, 0)


def measurement(timestamp="2026-12-10T09:00:00", disk_percent=50.0,
                process_count=100, cpu_percent=10.0, ram_percent=20.0,
                temperature_celsius=None):
    """Builds a measurement in which all values are in the green zone."""
    return {
        "timestamp": timestamp,
        "disk_percent": disk_percent,
        "process_count": process_count,
        "cpu_percent": cpu_percent,
        "ram_percent": ram_percent,
        "temperature_celsius": temperature_celsius,
    }


# --- measurement_status ---

def test_all_values_in_the_green_zone_are_ok():
    levels = measurement_status(measurement())

    assert levels == {
        "disk_percent": OK,
        "process_count": OK,
        "cpu_percent": OK,
        "ram_percent": OK,
    }


def test_disk_exactly_at_the_soft_limit_is_still_ok():
    levels = measurement_status(measurement(disk_percent=80.0))

    assert levels["disk_percent"] == OK


def test_disk_just_above_the_soft_limit_is_soft():
    levels = measurement_status(measurement(disk_percent=80.1))

    assert levels["disk_percent"] == SOFT


def test_disk_exactly_at_the_hard_limit_is_still_soft():
    levels = measurement_status(measurement(disk_percent=90.0))

    assert levels["disk_percent"] == SOFT


def test_disk_above_the_hard_limit_is_hard():
    levels = measurement_status(measurement(disk_percent=95.5))

    assert levels["disk_percent"] == HARD


def test_missing_value_is_skipped():
    levels = measurement_status(measurement(cpu_percent=None))

    assert "cpu_percent" not in levels
    assert levels["disk_percent"] == OK


def test_temperature_is_not_rated():
    levels = measurement_status(measurement(temperature_celsius=99.0))

    assert "temperature_celsius" not in levels


def test_own_thresholds_can_be_passed():
    thresholds = {"disk_percent": {"soft_limit": 10, "hard_limit": 20}}

    levels = measurement_status(measurement(disk_percent=50.0), thresholds)

    assert levels == {"disk_percent": HARD}


# --- client_status ---

def test_client_status_is_ok_if_everything_is_ok():
    assert client_status(measurement()) == OK


def test_client_status_is_the_worst_level():
    last = measurement(ram_percent=88.0, disk_percent=95.5)

    assert client_status(last) == HARD


def test_client_status_is_soft_if_one_value_is_soft():
    assert client_status(measurement(ram_percent=88.0)) == SOFT


def test_client_without_measurement_has_no_status():
    assert client_status(None) is None


def test_client_without_rated_values_is_ok():
    last = measurement(disk_percent=None, process_count=None,
                       cpu_percent=None, ram_percent=None)

    assert client_status(last) == OK


# --- is_offline ---

def test_fresh_measurement_is_online():
    assert is_offline(measurement("2026-12-10T09:04:00"), NOW) is False


def test_measurement_exactly_five_minutes_old_is_still_online():
    assert is_offline(measurement("2026-12-10T09:00:00"), NOW) is False


def test_measurement_older_than_five_minutes_is_offline():
    assert is_offline(measurement("2026-12-10T08:59:59"), NOW) is True


def test_hours_old_measurement_is_offline():
    assert is_offline(measurement("2026-12-10T03:00:00"), NOW) is True


def test_client_without_measurement_counts_as_offline():
    assert is_offline(None, NOW) is True


def test_own_offline_time_can_be_passed():
    old_measurement = measurement("2026-12-10T08:00:00")

    assert is_offline(old_measurement, NOW, timedelta(hours=2)) is False


# --- measurement_problems ---

def test_without_exceeding_there_are_no_problems():
    assert measurement_problems(measurement()) == []


def test_exactly_at_the_soft_limit_is_no_problem():
    assert measurement_problems(measurement(disk_percent=80.0)) == []


def test_above_the_soft_limit_names_the_soft_limit():
    problems = measurement_problems(measurement(ram_percent=88.0))

    assert problems == [{
        "metric": "ram_percent",
        "value": 88.0,
        "level": SOFT,
        "limit": 80,
    }]


def test_above_the_hard_limit_names_the_hard_limit():
    problems = measurement_problems(measurement(disk_percent=95.5))

    assert problems[0]["level"] == HARD
    assert problems[0]["limit"] == 90


def test_several_problems_in_one_measurement():
    last = measurement(disk_percent=95.5, process_count=322)

    problems = measurement_problems(last)

    metrics = [problem["metric"] for problem in problems]
    assert sorted(metrics) == ["disk_percent", "process_count"]


def test_missing_value_is_no_problem():
    assert measurement_problems(measurement(cpu_percent=None)) == []


# --- display_level ---

def test_client_without_measurement_has_level_no_data():
    assert display_level(None, NOW) == NO_DATA


def test_offline_comes_before_the_old_status():
    old_hard_measurement = measurement("2026-12-10T03:00:00", disk_percent=95.5)

    assert display_level(old_hard_measurement, NOW) == OFFLINE


def test_online_client_gets_its_status():
    last = measurement("2026-12-10T09:04:00", disk_percent=95.5)

    assert display_level(last, NOW) == HARD


def test_exactly_five_minutes_old_is_not_offline_yet():
    assert display_level(measurement("2026-12-10T09:00:00"), NOW) == OK


# --- Together with the included mock data ---

def test_mock_data_contains_all_cases_of_the_plan():
    clients = MockDataSource().get_clients()
    last_measurements = [client["last_measurement"] for client in clients]

    statuses = [client_status(last) for last in last_measurements]
    assert OK in statuses
    assert SOFT in statuses
    assert HARD in statuses
    assert None in statuses, "A client without measurements is missing"

    existing = [last for last in last_measurements if last is not None]
    offline = [is_offline(last, NOW) for last in existing]
    assert True in offline, "A client with an old measurement is missing"
    assert False in offline, "A client with a current measurement is missing"

    disks = [last["disk_percent"] for last in existing]
    assert 80.0 in disks, "A client exactly at the soft limit is missing"

    temperatures = [last["temperature_celsius"] for last in existing]
    assert None in temperatures, "A client without temperature is missing"
    assert any(value is not None for value in temperatures), \
        "A client with temperature is missing"
