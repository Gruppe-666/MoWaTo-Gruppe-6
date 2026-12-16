"""Module temperature: reads temperature sensors on Linux.

Linux:   psutil.sensors_temperatures() returns the values directly.
Windows: no temperature is measured (decision 0019). The package that read it
         crashed Python when it exited, and without administrator rights
         Windows usually reports no CPU temperature anyway.
"""

import os

import psutil

# Sensor groups on Linux that belong to the CPU:
# coretemp (Intel), k10temp and zenpower (AMD), cpu_thermal (Raspberry Pi).
CPU_SENSOR_GROUPS = {"coretemp", "k10temp", "zenpower", "cpu_thermal"}

WINDOWS_HINT = (
    "Windows temperature is not measured: the library that read it crashed "
    "Python when it exited, and without administrator rights Windows usually "
    "reports no CPU temperature anyway."
)


def linux_temperatures():
    """Reads all temperature sensors via psutil (Linux only)."""
    # sensors_temperatures does not exist at all on Windows.
    sensor_function = getattr(psutil, "sensors_temperatures", None)
    if sensor_function is None:
        return []

    values = []
    for group, sensors in sensor_function().items():
        for sensor in sensors:
            # Some sensors report 0 or nothing when they are not in use.
            if sensor.current is None or sensor.current <= 0:
                continue
            values.append({
                "device": "CPU" if group in CPU_SENSOR_GROUPS else group,
                "sensor": sensor.label or group,
                "celsius": round(sensor.current, 1),
            })
    return values


def highest_cpu_temperature(values):
    """Returns the highest CPU value, or None if there is none."""
    cpu_values = [value["celsius"] for value in values if value["device"] == "CPU"]
    if not cpu_values:
        return None
    return max(cpu_values)


def measure_temperature(operating_system=None):
    """Collects all temperatures and the highest CPU value.

    On Windows nothing is read: cpu_celsius is None and "hint" says why.
    If a sensor on Linux is broken, nothing crashes either: cpu_celsius is
    None then, and "hint" says what went wrong.
    """
    if operating_system is None:
        operating_system = os.name

    # Decision 0019: on Windows we do not read temperatures at all.
    if operating_system == "nt":
        return {"cpu_celsius": None, "values": [], "hint": WINDOWS_HINT}

    hint = None
    try:
        values = linux_temperatures()
    except Exception as error:  # noqa: BLE001 (reason in the comment)
        # As an exception we catch every error here: a sensor driver may raise
        # other errors than OSError. The temperature is optional; a broken
        # sensor must not stop the whole run.
        values = []
        hint = f"Temperature measurement failed: {error}"

    cpu_celsius = highest_cpu_temperature(values)
    if cpu_celsius is None and hint is None:
        hint = "This computer reports no CPU temperature."

    return {"cpu_celsius": cpu_celsius, "values": values, "hint": hint}
