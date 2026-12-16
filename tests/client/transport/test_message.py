"""Tests for src/client/message.py."""

import pytest

from src.backend.domain.validation import validate_measurement
from src.client.transport import message


def test_fullest_disk_counts(sample_measurements):
    assert message.fullest_disk_usage(sample_measurements["disks"]) == 85.0


def test_without_disk_there_is_an_error():
    with pytest.raises(ValueError):
        message.fullest_disk_usage([])


def test_message_has_the_flat_fields_of_the_api(sample_measurements):
    result = message.build_message(sample_measurements, "pc-lab-01")

    assert result["client_id"] == "pc-lab-01"
    assert result["hostname"] == "pc-test"
    assert result["disk_percent"] == 85.0
    assert result["process_count"] == 120
    assert result["cpu_percent"] == 35.0
    assert result["ram_percent"] == 62.5
    assert result["temperature_celsius"] == 55.0
    assert result["details"] is sample_measurements


@pytest.mark.parametrize("cpu_celsius", [55.0, None])
def test_backend_accepts_the_message(sample_measurements, cpu_celsius):
    # Contract test: the backend validation must not complain.
    # If someone changes the format on one side, this test turns red.
    sample_measurements["temperature"]["cpu_celsius"] = cpu_celsius
    result = message.build_message(sample_measurements, "pc-lab-01")
    assert validate_measurement(result) == []
