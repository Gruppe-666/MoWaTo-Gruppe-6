"""Module message: builds the message for the backend from the measurements.

The backend expects the fields from docs/API.md flat on the top level
(decision 0006). We send all other measurements along under "details".
The backend allows additional fields but does not store them yet.
"""


def fullest_disk_usage(disks):
    """Returns the usage of the fullest disk in percent.

    We take the fullest drive so that a full data drive raises an alarm too,
    not only C:\\ or / (decision 0009).
    """
    if not disks:
        raise ValueError("No disk was found.")
    return max(disk["usage_percent"] for disk in disks)


def build_message(measurements, client_id):
    """Converts the measurements from measurement.measure_all() to the API format."""
    return {
        "client_id": client_id,
        "hostname": measurements["system"]["hostname"],
        "operating_system": measurements["system"]["operating_system"],
        "timestamp": measurements["timestamp"],
        "disk_percent": fullest_disk_usage(measurements["disks"]),
        "process_count": measurements["processes"]["count"],
        "cpu_percent": measurements["cpu"]["usage_percent"],
        "ram_percent": measurements["ram"]["usage_percent"],
        "temperature_celsius": measurements["temperature"]["cpu_celsius"],
        "details": measurements,
    }
