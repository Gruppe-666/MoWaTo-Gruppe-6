"""Module temperature: reads temperature sensors on Linux and Windows.

Linux:   psutil.sensors_temperatures() returns the values directly.
Windows: psutil cannot do this. We use the package PyLibreHardwareMonitor
         (listed in requirements.txt). Without administrator rights, Windows
         usually does not report a CPU temperature. Then cpu_celsius is None.
"""

import os

import psutil

# Sensor groups on Linux that belong to the CPU:
# coretemp (Intel), k10temp and zenpower (AMD), cpu_thermal (Raspberry Pi).
CPU_SENSOR_GROUPS = {"coretemp", "k10temp", "zenpower", "cpu_thermal"}

WINDOWS_HINT = (
    "Without administrator rights, Windows usually reports no CPU temperature."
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


def windows_temperatures():
    """Reads CPU and GPU temperatures via LibreHardwareMonitor (Windows only)."""
    # Import only here, because the package is installed on Windows only.
    from PyLibreHardwareMonitor import Computer

    computer = Computer(IsCpuEnabled=True, IsGpuEnabled=True)
    values = []
    for device, hardware_list in (("CPU", computer.cpu), ("GPU", computer.gpu)):
        for hardware_name, sensor_data in hardware_list.items():
            for sensor, celsius in sensor_data.get("Temperature", {}).items():
                # "Distance to TjMax" is a distance to the maximum temperature,
                # not a temperature, although LibreHardwareMonitor files it so.
                if "distance" in sensor.lower():
                    continue
                if isinstance(celsius, (int, float)) and celsius > 0:
                    values.append({
                        "device": device,
                        "sensor": f"{hardware_name} - {sensor}",
                        "celsius": round(celsius, 1),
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

    If a sensor or a package is missing, nothing crashes: cpu_celsius is
    None then, and "hint" says why.
    """
    if operating_system is None:
        operating_system = os.name

    hint = None
    try:
        if operating_system == "nt":
            values = windows_temperatures()
        else:
            values = linux_temperatures()
    except Exception as error:  # noqa: BLE001 (reason in the comment)
        # As an exception we catch every error here: LibreHardwareMonitor runs
        # on .NET, and its errors are not OSError. The temperature is
        # optional; a broken sensor must not stop the whole run.
        values = []
        hint = f"Temperature measurement failed: {error}"

    cpu_celsius = highest_cpu_temperature(values)
    if cpu_celsius is None and hint is None:
        if operating_system == "nt":
            hint = WINDOWS_HINT
        else:
            hint = "This computer reports no CPU temperature."

    return {"cpu_celsius": cpu_celsius, "values": values, "hint": hint}
