"""Tests for src/client/temperature.py."""

import sys
from types import SimpleNamespace

from src.client.collect import temperature


def sensor(label, celsius):
    """Builds a fake sensor value, as psutil returns it."""
    return SimpleNamespace(label=label, current=celsius)


def test_linux_assigns_cpu_groups_and_skips_empty_values(monkeypatch):
    sensors = {
        "coretemp": [sensor("Package id 0", 52.0), sensor("Core 0", 50.0)],
        "nvme": [sensor("Composite", 41.85)],
        "thinkpad": [sensor("", 0.0), sensor("", None)],
    }
    monkeypatch.setattr(temperature.psutil, "sensors_temperatures",
                        lambda: sensors, raising=False)

    values = temperature.linux_temperatures()

    assert values == [
        {"device": "CPU", "sensor": "Package id 0", "celsius": 52.0},
        {"device": "CPU", "sensor": "Core 0", "celsius": 50.0},
        {"device": "nvme", "sensor": "Composite", "celsius": 41.9},
    ]


def test_highest_cpu_temperature_ignores_other_devices():
    values = [
        {"device": "CPU", "sensor": "Core 0", "celsius": 50.0},
        {"device": "CPU", "sensor": "Core 1", "celsius": 61.0},
        {"device": "GPU", "sensor": "Hotspot", "celsius": 80.0},
    ]
    assert temperature.highest_cpu_temperature(values) == 61.0
    assert temperature.highest_cpu_temperature([]) is None


def test_measure_linux_with_cpu_value(monkeypatch):
    monkeypatch.setattr(temperature, "linux_temperatures",
                        lambda: [{"device": "CPU", "sensor": "Core 0", "celsius": 48.0}])

    result = temperature.measure_temperature(operating_system="posix")

    assert result["cpu_celsius"] == 48.0
    assert result["hint"] is None


def test_windows_without_cpu_value_gives_hint(monkeypatch):
    # list() returns an empty list: "no sensors found".
    monkeypatch.setattr(temperature, "windows_temperatures", list)

    result = temperature.measure_temperature(operating_system="nt")

    assert result["cpu_celsius"] is None
    assert result["hint"] == temperature.WINDOWS_HINT


def test_error_in_the_sensor_package_does_not_stop_the_measurement(monkeypatch):
    def broken():
        raise ImportError("PyLibreHardwareMonitor is missing")

    monkeypatch.setattr(temperature, "windows_temperatures", broken)

    result = temperature.measure_temperature(operating_system="nt")

    assert result["cpu_celsius"] is None
    assert "PyLibreHardwareMonitor is missing" in result["hint"]


def test_windows_reads_librehardwaremonitor_without_distance_sensors(monkeypatch):
    class FakeComputer:
        def __init__(self, **settings):
            self.cpu = {"Intel Core i5": {"Temperature": {
                "CPU Package": 55.0,
                "Core #1 Distance to TjMax": 45.0,
            }}}
            self.gpu = {}

    # A fake module in sys.modules: "from PyLibreHardwareMonitor import
    # Computer" then finds our fake instead of the real package.
    fake_module = SimpleNamespace(Computer=FakeComputer)
    monkeypatch.setitem(sys.modules, "PyLibreHardwareMonitor", fake_module)

    values = temperature.windows_temperatures()

    assert values == [{"device": "CPU", "sensor": "Intel Core i5 - CPU Package",
                       "celsius": 55.0}]
