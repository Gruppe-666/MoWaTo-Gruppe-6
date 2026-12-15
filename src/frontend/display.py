"""Module display: prepares clients and measurements for the pages.

This is where calculating and formatting happens: texts, levels, bars,
the problem list, data for the charts. The HTML templates only show the
finished values. Because this module does not know Flask, it can be tested
with pytest without a browser and without a server.

app.py fetches the data from the data source and calls the functions here.
"""

import math
from datetime import datetime, timedelta
from urllib.parse import quote

from src.client.alarm import HARD, OK, SOFT
from src.frontend.status import (
    NO_DATA,
    OFFLINE,
    THRESHOLDS,
    client_status,
    display_level,
    measurement_problems,
    measurement_status,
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

# For which levels the browser plays an alarm sound. Deliberately not soft:
# warnings are frequent, a sound for each would soon only be annoying.
# This matches alarm.py, where only hard sends an email too.
SOUND_FOR = [HARD, OFFLINE]

# How often the browser asks for new alarms. The measuring task of the client
# runs every minute, asking more often than every few seconds is pointless.
POLL_SECONDS = 10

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


def status_reason(levels, level):
    """Returns the names of the metrics that have this level, e.g. 'Disk'."""
    names = []
    for metric, metric_level in levels.items():
        if metric_level == level:
            names.append(METRICS[metric]["name"])
    return ", ".join(names)


def status_text(level, last_measurement, levels):
    """Returns the text for the status column, e.g. 'hard: Disk'."""
    if level in (SOFT, HARD):
        return f"{level}: {status_reason(levels, level)}"
    if level == OFFLINE:
        return f"offline (last: {client_status(last_measurement)})"
    return level


def detail_url(client):
    """Returns the address of the detail page of a client."""
    # quote() makes special characters in the ID fit for an address, e.g. a
    # space becomes "%20". The route in app.py takes <path:...>, so that an
    # ID with "/" works too.
    return "/clients/" + quote(client["id"])


def sort_key(entry):
    """Sorts by level (problems first), then by hostname."""
    return (ORDER.index(entry["level"]), entry["hostname"])


def build_overview(clients, now):
    """Prepares the clients as rows for the overview table."""
    # Calculating happens here, the HTML template only shows. That way this
    # function can be tested without a browser and without Flask.
    rows = []
    for client in clients:
        last_measurement = client["last_measurement"]
        level = display_level(last_measurement, now)
        if last_measurement is None:
            levels = {}
            last_report = "never"
        else:
            levels = measurement_status(last_measurement)
            timestamp = datetime.fromisoformat(last_measurement["timestamp"])
            last_report = format_age(timestamp, now)
        cells = []
        for metric in METRICS:
            cells.append(build_cell(metric, last_measurement, levels))
        rows.append({
            "hostname": client["hostname"],
            "operating_system": client["operating_system"],
            "detail_url": detail_url(client),
            "level": level,
            "status_text": status_text(level, last_measurement, levels),
            "status_symbol": APPEARANCE[level]["symbol"],
            "status_class": APPEARANCE[level]["css_class"],
            "last_report": last_report,
            "last_report_exact": format_timestamp(last_measurement),
            "cells": cells,
        })
    return sorted(rows, key=sort_key)


# --- Section "At a glance" ---

def summary(rows):
    """Counts how many clients there are in total and per level."""
    count = {"total": len(rows)}
    for level in ORDER:
        count[level] = 0
    for row in rows:
        count[row["level"]] += 1
    return count


def build_tiles(count):
    """Prepares the numbers from summary() as tiles."""
    tiles = [{"title": "total", "count": count["total"],
              "symbol": "", "css_class": "level-total"}]
    for level in [OK, SOFT, HARD, OFFLINE, NO_DATA]:
        tiles.append({
            "title": level,
            "count": count[level],
            "symbol": APPEARANCE[level]["symbol"],
            "css_class": APPEARANCE[level]["css_class"],
        })
    return tiles


# --- List "Current problems" ---

def problem_text(problem):
    """Describes a problem, e.g. 'Disk 95.5 % (hard limit 90 %)'."""
    metric = METRICS[problem["metric"]]
    if problem["level"] == HARD:
        limit_name = "hard limit"
    else:
        limit_name = "soft limit"
    value = format_value(problem["value"], metric["unit"])
    limit = format_value(problem["limit"], metric["unit"])
    return f"{metric['name']} {value} ({limit_name} {limit})"


def current_problems(clients, now):
    """Returns all exceeded thresholds and offline clients, sorted."""
    problems = []
    for client in clients:
        last_measurement = client["last_measurement"]
        level = display_level(last_measurement, now)
        # Per problem: level, what is affected (metric or "offline") and the
        # text for the page.
        texts = []
        if level == OFFLINE:
            # Only report "offline", not the old thresholds: they are
            # outdated and would fill the list with false alarms.
            timestamp = datetime.fromisoformat(last_measurement["timestamp"])
            duration = format_duration(timestamp, now)
            texts.append((OFFLINE, OFFLINE, "offline for " + duration))
        elif level in (SOFT, HARD):
            for problem in measurement_problems(last_measurement):
                texts.append((problem["level"], problem["metric"],
                              problem_text(problem)))
        # With ok and no data, texts stays empty: no problem.
        for problem_level, affected, text in texts:
            problems.append({
                "key": problem_key(client, affected, problem_level),
                "hostname": client["hostname"],
                "detail_url": detail_url(client),
                "level": problem_level,
                "symbol": APPEARANCE[problem_level]["symbol"],
                "css_class": APPEARANCE[problem_level]["css_class"],
                "text": text,
            })
    return sorted(problems, key=sort_key)


def problem_key(client, affected, level):
    """Returns a fixed identifier for a problem, e.g. 'pc-1|ram_percent|hard'."""
    # The text of a problem contains the value and so changes with every
    # measurement. The key stays the same as long as it is the same problem.
    # That is how alarm.js in the browser recognises whether a problem is new.
    return f"{client['id']}|{affected}|{level}"


# --- Alarm sound in the browser ---

def alarm_messages(problems):
    """Picks the current problems that trigger a sound."""
    # Decided here in Python instead of in alarm.js, so that pytest can check
    # it. The JavaScript only compares: is a key new?
    messages = []
    for problem in problems:
        if problem["level"] in SOUND_FOR:
            messages.append({
                "key": problem["key"],
                "hostname": problem["hostname"],
                "level": problem["level"],
                "text": problem["text"],
            })
    return messages


def build_test_alarm(number):
    """Builds a made-up alarm to demonstrate the alarm sound."""
    # The number is part of the key. That way every test alarm is new and it
    # beeps at every click, not only the first.
    return {
        "key": f"demo-pc|test-alarm|{number}",
        "hostname": "demo-pc",
        "level": HARD,
        "text": f"Test alarm no. {number} (demo only)",
    }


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
