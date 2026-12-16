"""Module display: how levels and values look on the pages.

Shared by the overview (overview.py) and the detail page (detail.py):
symbol and CSS class per level, name and unit per metric, values and times
as text, table cells with bar. Because the modules in logic/ do not know
Flask, they can be tested with pytest without a browser and without a server.
"""

from datetime import datetime
from urllib.parse import quote

from src.common.levels import HARD, OK, SOFT
from src.frontend.logic.status import (
    NO_DATA,
    OFFLINE,
    THRESHOLDS,
)

NOT_AVAILABLE = "not available"

# How every level looks on the page. The CSS class chooses the colour in
# static/style.css. The symbol is shown in addition, so that you can tell the
# level without colours too, e.g. with colour blindness.
APPEARANCE = {
    OK: {"symbol": "✔", "css_class": "level-ok"},
    SOFT: {"symbol": "⚠", "css_class": "level-soft"},
    HARD: {"symbol": "✖", "css_class": "level-hard"},
    OFFLINE: {"symbol": "⊘", "css_class": "level-offline"},
    NO_DATA: {"symbol": "?", "css_class": "level-no-data"},
}

# Order in the table and the problem list: problems first.
ORDER = [HARD, SOFT, OFFLINE, NO_DATA, OK]

# Display name and unit per metric. The order here is the order of the
# columns. Thresholds are deliberately NOT here, but only in THRESHOLDS in
# status.py, so that they exist in one place only.
METRICS = {
    "cpu_percent": {"name": "CPU", "unit": "%"},
    "ram_percent": {"name": "RAM", "unit": "%"},
    "disk_percent": {"name": "Disk", "unit": "%"},
    "process_count": {"name": "Processes", "unit": ""},
    "temperature_celsius": {"name": "Temperature", "unit": "°C"},
}

# How dates are shown on the pages, e.g. "2026-12-10 09:00". Year first:
# that cannot be confused, whatever country you are from.
DATE_FORMAT = "%Y-%m-%d %H:%M"


# --- Values and times as text ---

def format_timestamp(measurement):
    """Returns the timestamp of a measurement readably, without one 'no data'."""
    if measurement is None:
        return NO_DATA
    timestamp = datetime.fromisoformat(measurement["timestamp"])
    return timestamp.strftime(DATE_FORMAT)


def format_value(value, unit):
    """Returns a value with one decimal place and unit, e.g. '95.5 %'."""
    if value is None:
        return NOT_AVAILABLE
    if isinstance(value, int):
        # Integers (process count, thresholds) without a decimal place.
        text = str(value)
    else:
        text = f"{value:.1f}"
    if unit:
        text = text + " " + unit
    return text


def format_duration(start, end):
    """Returns the time between two moments roughly, e.g. '6 h'."""
    minutes = int((end - start).total_seconds() // 60)
    if minutes < 1:
        return "less than 1 min"
    if minutes < 60:
        return f"{minutes} min"
    hours = minutes // 60
    if hours < 24:
        return f"{hours} h"
    days = hours // 24
    if days == 1:
        return "1 day"
    return f"{days} days"


def format_age(timestamp, now):
    """Returns how long ago a moment was, e.g. '5 min ago'."""
    # If the moment is in the future (wrong clock on the client), the number
    # of seconds is negative. That also counts as "just now" here.
    if (now - timestamp).total_seconds() < 60:
        return "just now"
    return format_duration(timestamp, now) + " ago"


# --- Table cells ---

def bar_width(metric, value, thresholds=THRESHOLDS):
    """Returns the width of the bar in percent, without a bar None."""
    if value is None:
        return None
    if METRICS[metric]["unit"] == "%":
        width = value
    elif metric in thresholds:
        # Not a percentage (e.g. process count): the bar is full when the
        # hard limit is reached.
        width = value / thresholds[metric]["hard_limit"] * 100
    else:
        # Without thresholds (e.g. temperature) there is no scale.
        return None
    return round(min(max(width, 0), 100))


def build_cell(metric, measurement, levels):
    """Prepares a metric as a table cell: text, level and bar."""
    if measurement is None:
        value = None
    else:
        value = measurement.get(metric)
    level = levels.get(metric)
    if level is None:
        # Value missing or not rated (temperature).
        css_class = "value-unrated"
    else:
        css_class = "value-" + level
    if level in (SOFT, HARD):
        symbol = APPEARANCE[level]["symbol"]
    else:
        symbol = ""
    return {
        "text": format_value(value, METRICS[metric]["unit"]),
        "missing": value is None,
        "css_class": css_class,
        "symbol": symbol,
        "bar": bar_width(metric, value),
    }


def detail_url(client):
    """Returns the address of the detail page of a client."""
    # quote() makes special characters in the ID fit for an address, e.g. a
    # space becomes "%20". The route in app.py takes <path:...>, so that an
    # ID with "/" works too.
    return "/clients/" + quote(client["id"])


def sort_key(entry):
    """Sorts by level (problems first), then by hostname."""
    return (ORDER.index(entry["level"]), entry["hostname"])
