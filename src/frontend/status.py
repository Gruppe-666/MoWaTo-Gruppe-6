"""Module status: calculates the status of measurements and clients for the frontend.

The rule for ok/soft/hard is in alarm.check_value(). This module does not
write it again, but applies it to the measurements. That way the same rule
applies in the agent and in the frontend.
"""

from datetime import datetime, timedelta

from src.client.alarm import HARD, OK, SOFT, check_value

# Preliminary thresholds per metric, see docs/Frontend-Plan.md.
# Disk and process count: defaults of the agent (src/client/config.py).
# CPU and RAM: not decided yet.
# Metrics without an entry here (e.g. temperature_celsius) are not rated.
THRESHOLDS = {
    "disk_percent": {"soft_limit": 80, "hard_limit": 90},
    "process_count": {"soft_limit": 250, "hard_limit": 400},
    "cpu_percent": {"soft_limit": 80, "hard_limit": 95},
    "ram_percent": {"soft_limit": 80, "hard_limit": 95},
}

# Preliminary: depends on the measuring interval.
OFFLINE_AFTER = timedelta(minutes=5)

# The levels from good to bad. The further back, the worse.
LEVELS_FROM_GOOD_TO_BAD = [OK, SOFT, HARD]

# Two more levels that only exist in the display, not in alarm.py:
# a client has not reported for too long, or never.
OFFLINE = "offline"
NO_DATA = "no data"


def measurement_status(measurement, thresholds=THRESHOLDS):
    """Returns the level for every rated metric of a measurement."""
    result = {}
    for metric, limits in thresholds.items():
        value = measurement.get(metric)
        if value is None:
            # Value not available, e.g. temperature on Windows.
            # This is not an error, see decision 0001.
            continue
        result[metric] = check_value(
            value, limits["soft_limit"], limits["hard_limit"])
    return result


def client_status(last_measurement, thresholds=THRESHOLDS):
    """Returns the worst level of the last measurement, without one None."""
    if last_measurement is None:
        return None

    worst = OK
    for level in measurement_status(last_measurement, thresholds).values():
        rank = LEVELS_FROM_GOOD_TO_BAD.index(level)
        so_far = LEVELS_FROM_GOOD_TO_BAD.index(worst)
        if rank > so_far:
            worst = level
    return worst


def is_offline(last_measurement, now, offline_after=OFFLINE_AFTER):
    """Checks whether the last measurement is older than offline_after."""
    # now comes as a parameter instead of calling datetime.now() here.
    # That way tests always give the same result, no matter when they run.
    if last_measurement is None:
        return True
    timestamp = datetime.fromisoformat(last_measurement["timestamp"])
    return now - timestamp > offline_after


def measurement_problems(measurement, thresholds=THRESHOLDS):
    """Returns one entry for every exceeded threshold of a measurement."""
    problems = []
    for metric, level in measurement_status(measurement, thresholds).items():
        if level == OK:
            continue
        # With hard the hard limit is exceeded, with soft the soft limit.
        if level == HARD:
            limit = thresholds[metric]["hard_limit"]
        else:
            limit = thresholds[metric]["soft_limit"]
        problems.append({
            "metric": metric,
            "value": measurement[metric],
            "level": level,
            "limit": limit,
        })
    return problems


def display_level(last_measurement, now, thresholds=THRESHOLDS,
                  offline_after=OFFLINE_AFTER):
    """Returns the one level a client is displayed with."""
    if last_measurement is None:
        return NO_DATA
    # Offline comes first: the values are outdated, their status no longer
    # means anything. A client with an old "ok" measurement must not look
    # healthy.
    if is_offline(last_measurement, now, offline_after):
        return OFFLINE
    return client_status(last_measurement, thresholds)
