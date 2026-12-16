"""Module checks: checks a message against the thresholds.

The actual work (determine the level, log, mail) is done by check_alarm()
from alarm.py. This module only calls it once for every measurement.
"""

from src.client.alerting.alarm import check_alarm, send_email

# Text for the alarm message per measurement.
DESCRIPTIONS = {
    "disk_percent": "Disk usage in % (fullest drive)",
    "process_count": "Number of running processes",
    "cpu_percent": "CPU usage in %",
    "ram_percent": "RAM usage in %",
    "temperature_celsius": "CPU temperature in °C",
}


def check_thresholds(message, thresholds, log_file,
                     mail_settings=None, mail_sender=send_email):
    """Checks all measurements that have a threshold and returns the level of each."""
    levels = {}
    for metric, limits in thresholds.items():
        value = message.get(metric)
        # The temperature is None, e.g. on Windows without admin rights.
        # A missing value cannot be checked.
        if value is None:
            continue
        levels[metric] = check_alarm(
            value,
            limits["soft_limit"],
            limits["hard_limit"],
            DESCRIPTIONS.get(metric, metric),
            log_file=str(log_file),
            mail_settings=mail_settings,
            mail_sender=mail_sender,
        )
    return levels
