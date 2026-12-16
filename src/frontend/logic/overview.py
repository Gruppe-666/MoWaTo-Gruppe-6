"""Module overview: prepares all clients for the overview page.

Rows of the table, tiles "At a glance" and the list "Current problems".
"""

from datetime import datetime

from src.common.levels import HARD, OK, SOFT
from src.frontend.logic.display import (
    APPEARANCE,
    METRICS,
    ORDER,
    build_cell,
    detail_url,
    format_age,
    format_duration,
    format_timestamp,
    format_value,
    sort_key,
)
from src.frontend.logic.status import (
    NO_DATA,
    OFFLINE,
    client_status,
    display_level,
    measurement_problems,
    measurement_status,
)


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
