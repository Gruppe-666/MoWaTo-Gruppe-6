"""Shared fixtures for the client tests and the contract test (test_contract.py).

pytest loads conftest.py automatically. Every test can request the fixtures
below as parameters, without importing them.
"""

import pytest


@pytest.fixture
def sample_measurements():
    """Returns measurements as measurement.measure_all() delivers them."""
    return {
        "timestamp": "2026-12-15T10:00:00",
        "system": {
            "hostname": "pc-test",
            "operating_system": "Linux",
            "os_version": "6.8.0",
            "os_build": "#1 SMP",
            "architecture": "x86_64",
            "processor": None,
            "python_version": "3.14.0",
        },
        "cpu": {
            "usage_percent": 35.0,
            "usage_per_core_percent": [30.0, 40.0],
            "physical_cores": 2,
            "logical_cores": 2,
            "frequency_mhz": 2400,
            "max_frequency_mhz": 4200,
            "load_average": [0.5, 0.4, 0.3],
        },
        "ram": {
            "total_gib": 16.0,
            "available_gib": 6.0,
            "used_gib": 10.0,
            "usage_percent": 62.5,
            "swap_total_gib": 4.0,
            "swap_used_gib": 0.0,
            "swap_usage_percent": 0.0,
        },
        "disks": [
            {"path": "/", "device": "/dev/sda1", "file_system": "ext4",
             "total_gib": 100.0, "used_gib": 50.0, "free_gib": 50.0,
             "usage_percent": 50.0},
            {"path": "/data", "device": "/dev/sdb1", "file_system": "ext4",
             "total_gib": 100.0, "used_gib": 85.0, "free_gib": 15.0,
             "usage_percent": 85.0},
        ],
        "network": {
            "sent_mib": 10.0,
            "received_mib": 20.0,
            "errors_in": 0,
            "errors_out": 0,
            "interfaces": [],
        },
        "processes": {
            "count": 120,
            "by_cpu": [{"pid": 7, "name": "calculator", "user": "anna",
                        "cpu_percent": 12.5, "ram_percent": 1.0}],
            "by_ram": [{"pid": 8, "name": "browser", "user": "anna",
                        "cpu_percent": 1.0, "ram_percent": 20.0}],
        },
        "users": [{"name": "anna", "terminal": "tty1", "host": None,
                   "logged_in_since": "2026-12-15T08:00:00"}],
        "uptime": {"boot_time": "2026-12-15T08:00:00", "uptime_seconds": 7200},
        "battery": None,
        "temperature": {"cpu_celsius": 55.0, "values": [], "hint": None},
    }
