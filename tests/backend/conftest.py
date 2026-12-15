"""Shared fixtures for all backend tests.

pytest loads a file named conftest.py automatically. Every test in this
folder can request the fixtures defined here as a parameter, without
importing them.
"""

import pytest


@pytest.fixture
def measurement():
    """Returns a valid measurement, as a client sends it."""
    # Every test gets a fresh dict. If a test changes something, the next
    # test does not notice. Changing works e.g. with
    # measurement | {"cpu_percent": 200}   (returns a new dict)
    return {
        "client_id": "pc-lab-01",
        "hostname": "pc-lab-01",
        "operating_system": "Windows",
        "timestamp": "2026-12-10T09:00:00",
        "disk_percent": 72.5,
        "process_count": 180,
        "cpu_percent": 35.0,
        "ram_percent": 61.2,
        "temperature_celsius": None,
    }
