"""Tests for src/client/collect/temperature.py."""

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


def test_windows_measures_no_temperature_and_says_why(monkeypatch):
    def must_not_run():
        raise AssertionError("Windows must not read the sensors")

    monkeypatch.setattr(temperature, "linux_temperatures", must_not_run)

    result = temperature.measure_temperature(operating_system="nt")

    assert result == {"cpu_celsius": None, "values": [],
                      "hint": temperature.WINDOWS_HINT}
    assert "not measured" in result["hint"]


def test_error_in_the_sensor_driver_does_not_stop_the_measurement(monkeypatch):
    def broken():
        raise RuntimeError("sensor driver is broken")

    monkeypatch.setattr(temperature, "linux_temperatures", broken)

    result = temperature.measure_temperature(operating_system="posix")

    assert result["cpu_celsius"] is None
    assert "sensor driver is broken" in result["hint"]
