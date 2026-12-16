"""Module detail: prepares one client with its history for the detail page."""

import math
from datetime import datetime, timedelta

from src.frontend.logic.display import (
    METRICS,
    build_cell,
    format_timestamp,
)
from src.frontend.logic.overview import build_overview, current_problems
from src.frontend.logic.status import (
    THRESHOLDS,
    measurement_status,
)

# --- Detail page of a client ---

# Time ranges you can choose on the detail page: code in the address
# (?range=24h), text on the button and length.
RANGES = {
    "1h": {"text": "1 hour", "duration": timedelta(hours=1)},
    "24h": {"text": "24 hours", "duration": timedelta(hours=24)},
    "7d": {"text": "7 days", "duration": timedelta(days=7)},
    "30d": {"text": "30 days", "duration": timedelta(days=30)},
}
DEFAULT_RANGE = "24h"

# At most this many points per chart. If a client measures every minute, it
# has over 40 000 measurements after 30 days. Nobody can tell that many
# points apart, but they make the page slow.
MAX_POINTS = 360

# This many measurements are shown in the table below the charts.
TABLE_ROWS = 20

# Format of the time axis in the charts, e.g. "12-10 09:00".
CHART_TIME_FORMAT = "%m-%d %H:%M"


def choose_range(code):
    """Returns the code if it is a known range, otherwise the default."""
    # Anyone can change the address (?range=nonsense). Instead of an error
    # we then simply show the default.
    if code in RANGES:
        return code
    return DEFAULT_RANGE


def measurements_in_range(history, now, duration):
    """Returns only the measurements that are at most duration old."""
    limit = now - duration
    result = []
    for measurement in history:
        if datetime.fromisoformat(measurement["timestamp"]) >= limit:
            result.append(measurement)
    return result


def thin_out(measurements, max_points=MAX_POINTS):
    """Returns at most max_points measurements, evenly spread."""
    if len(measurements) <= max_points:
        return list(measurements)
    # Take every step-th measurement. math.ceil rounds up, so that it is
    # certainly not more than max_points. With 1000 measurements and 360
    # points, step = 3, i.e. every third measurement.
    step = math.ceil(len(measurements) / max_points)
    # [::step] is "slicing": from the start to the end in steps.
    chosen = measurements[::step]
    # The newest measurement should always be included, otherwise the chart
    # ends before the current value.
    if chosen[-1] is not measurements[-1]:
        if len(chosen) == max_points:
            chosen[-1] = measurements[-1]
        else:
            chosen.append(measurements[-1])
    return chosen


def build_charts(measurements, thresholds=THRESHOLDS):
    """Prepares the measurements as data for the charts (Chart.js)."""
    # The result goes as JSON to static/history.js. There it is only drawn.
    # Missing values stay None (in JSON: null). Chart.js leaves a gap at
    # these points instead of drawing a 0.
    timestamps = []
    for measurement in measurements:
        timestamp = datetime.fromisoformat(measurement["timestamp"])
        timestamps.append(timestamp.strftime(CHART_TIME_FORMAT))
    series = []
    for metric, display in METRICS.items():
        values = [measurement.get(metric) for measurement in measurements]
        limits = thresholds.get(metric, {})
        series.append({
            "key": metric,
            "name": display["name"],
            "unit": display["unit"],
            "values": values,
            "soft_limit": limits.get("soft_limit"),
            "hard_limit": limits.get("hard_limit"),
            # Without a single value (e.g. temperature on Windows) the page
            # shows a hint instead of an empty chart.
            "has_values": any(value is not None for value in values),
        })
    return {"timestamps": timestamps, "series": series}


def build_table_rows(measurements, count=TABLE_ROWS):
    """Returns the newest measurements as table rows, the newest first."""
    rows = []
    # reversed(): from back to front, so the newest first.
    for measurement in list(reversed(measurements))[:count]:
        levels = measurement_status(measurement)
        cells = []
        for metric in METRICS:
            cells.append(build_cell(metric, measurement, levels))
        rows.append({
            "timestamp": format_timestamp(measurement),
            "cells": cells,
        })
    return rows


def build_range_choice(active):
    """Returns the buttons for choosing the range, the active one marked."""
    choice = []
    for code, time_range in RANGES.items():
        choice.append({
            "code": code,
            "text": time_range["text"],
            "active": code == active,
        })
    return choice


def build_detail(client, history, now, time_range=DEFAULT_RANGE):
    """Prepares everything for the detail page of a client."""
    time_range = choose_range(time_range)
    # The header looks like the row of the client in the overview. That way
    # you recognise the client at once.
    header = build_overview([client], now)[0]
    in_range = measurements_in_range(history, now,
                                     RANGES[time_range]["duration"])
    return {
        "header": header,
        "problems": current_problems([client], now),
        "range": time_range,
        "range_text": RANGES[time_range]["text"],
        "range_choice": build_range_choice(time_range),
        "measurement_count": len(in_range),
        "charts": build_charts(thin_out(in_range)),
        "table": build_table_rows(in_range),
    }


def find_client(clients, client_id):
    """Returns the client with this ID, otherwise None."""
    for client in clients:
        if client["id"] == client_id:
            return client
    return None
