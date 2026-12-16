"""Tests for logic/overview.py: table rows, tiles and current problems."""

from src.common.levels import HARD, OK, SOFT
from src.frontend.data.datasource import MockDataSource
from src.frontend.logic.display import NOT_AVAILABLE, detail_url
from src.frontend.logic.overview import (
    build_overview,
    build_tiles,
    current_problems,
    summary,
)
from src.frontend.logic.status import NO_DATA, OFFLINE
from tests.frontend.helpers import NOW, client, measurement

# --- build_overview ---

def test_overview_normal_case():
    rows = build_overview([client("pc-1", measurement())], NOW)

    row = rows[0]
    assert row["hostname"] == "pc-1"
    assert row["level"] == OK
    assert row["status_text"] == OK
    assert row["last_report"] == "5 min ago"
    assert row["last_report_exact"] == "2026-12-10 09:00"
    assert row["detail_url"] == "/clients/pc-1"
    assert len(row["cells"]) == 5


def test_status_names_the_reason():
    last = measurement(disk_percent=95.5)

    rows = build_overview([client("pc-1", last)], NOW)

    assert rows[0]["status_text"] == "hard: Disk"
    assert rows[0]["status_class"] == "level-hard"


def test_status_names_only_the_worst_level():
    # Disk hard, processes only soft: the reason is only the disk.
    last = measurement(disk_percent=95.5, process_count=322)

    rows = build_overview([client("pc-1", last)], NOW)

    assert rows[0]["status_text"] == "hard: Disk"


def test_status_names_several_reasons_of_the_same_level():
    last = measurement(cpu_percent=85.0, ram_percent=88.0)

    rows = build_overview([client("pc-1", last)], NOW)

    assert rows[0]["status_text"] == "soft: CPU, RAM"


def test_offline_client_shows_the_last_status():
    old = measurement("2026-12-10T03:00:00")

    rows = build_overview([client("pc-old", old)], NOW)

    assert rows[0]["level"] == OFFLINE
    assert rows[0]["status_text"] == "offline (last: ok)"
    assert rows[0]["last_report"] == "6 h ago"


def test_overview_client_without_measurements():
    rows = build_overview([client("pc-new", None)], NOW)

    assert rows[0]["level"] == NO_DATA
    assert rows[0]["last_report"] == "never"
    texts = [cell["text"] for cell in rows[0]["cells"]]
    assert texts == [NOT_AVAILABLE] * 5


def test_problems_are_at_the_top_of_the_table():
    clients = [
        client("a-ok", measurement()),
        client("b-new", None),
        client("c-old", measurement("2026-12-10T03:00:00")),
        client("d-soft", measurement(ram_percent=88.0)),
        client("e-hard", measurement(disk_percent=95.5)),
    ]

    rows = build_overview(clients, NOW)

    names = [row["hostname"] for row in rows]
    assert names == ["e-hard", "d-soft", "c-old", "b-new", "a-ok"]


def test_same_level_sorted_by_hostname():
    clients = [client("pc-b", measurement()), client("pc-a", measurement())]

    names = [row["hostname"] for row in build_overview(clients, NOW)]

    assert names == ["pc-a", "pc-b"]


def test_overview_without_clients_is_empty():
    assert build_overview([], NOW) == []


def test_detail_url_with_special_characters():
    assert detail_url({"id": "pc lab/1"}) == "/clients/pc%20lab/1"


# --- summary and build_tiles ---

def test_summary_counts_every_level():
    clients = [
        client("ok-1", measurement()),
        client("ok-2", measurement()),
        client("hard", measurement(disk_percent=95.5)),
        client("old", measurement("2026-12-10T03:00:00")),
        client("new", None),
    ]

    count = summary(build_overview(clients, NOW))

    assert count == {"total": 5, OK: 2, SOFT: 0, HARD: 1,
                     OFFLINE: 1, NO_DATA: 1}


def test_levels_add_up_to_total():
    clients = MockDataSource().get_clients()

    count = summary(build_overview(clients, NOW))

    added = count[OK] + count[SOFT] + count[HARD] + \
        count[OFFLINE] + count[NO_DATA]
    assert added == count["total"]


def test_summary_without_clients():
    assert summary([])["total"] == 0


def test_tiles_in_a_fixed_order():
    count = summary([])

    titles = [tile["title"] for tile in build_tiles(count)]

    assert titles == ["total", OK, SOFT, HARD, OFFLINE, NO_DATA]


# --- current_problems ---

def test_problem_text_with_value_and_limit():
    clients = [client("srv-1", measurement(disk_percent=95.5))]

    problems = current_problems(clients, NOW)

    assert len(problems) == 1
    assert problems[0]["level"] == HARD
    assert problems[0]["text"] == "Disk 95.5 % (hard limit 90 %)"


def test_problem_without_unit():
    clients = [client("srv-1", measurement(process_count=322))]

    problems = current_problems(clients, NOW)

    assert problems[0]["text"] == "Processes 322 (soft limit 250)"


def test_offline_with_duration():
    clients = [client("pc-old", measurement("2026-12-10T03:00:00"))]

    problems = current_problems(clients, NOW)

    assert problems[0]["level"] == OFFLINE
    assert problems[0]["text"] == "offline for 6 h"


def test_offline_client_reports_no_old_thresholds():
    old_hard = measurement("2026-12-10T03:00:00", disk_percent=95.5)

    problems = current_problems([client("pc-old", old_hard)], NOW)

    assert [problem["level"] for problem in problems] == [OFFLINE]


def test_one_entry_per_exceeded_threshold():
    last = measurement(disk_percent=95.5, process_count=322)

    problems = current_problems([client("srv-1", last)], NOW)

    assert [problem["level"] for problem in problems] == [HARD, SOFT]


def test_problems_sorted_hard_before_soft_before_offline():
    clients = [
        client("a-old", measurement("2026-12-10T03:00:00")),
        client("b-soft", measurement(ram_percent=88.0)),
        client("c-hard", measurement(disk_percent=95.5)),
    ]

    problems = current_problems(clients, NOW)

    names = [problem["hostname"] for problem in problems]
    assert names == ["c-hard", "b-soft", "a-old"]


def test_exactly_at_the_limit_is_no_problem():
    clients = [client("pc-1", measurement(disk_percent=80.0))]

    assert current_problems(clients, NOW) == []


def test_client_without_measurements_is_no_problem():
    assert current_problems([client("pc-new", None)], NOW) == []


# --- Keys and alarm sound ---

def test_key_from_client_metric_and_level():
    clients = [client("srv-1", measurement(disk_percent=95.5))]

    problems = current_problems(clients, NOW)

    assert problems[0]["key"] == "srv-1|disk_percent|hard"


def test_key_stays_the_same_when_the_value_changes():
    # Most important case: if the disk rises from 95 to 96 %, that is not a
    # new problem. Otherwise it would beep at every measurement.
    before = current_problems(
        [client("srv-1", measurement(disk_percent=95.0))], NOW)
    after = current_problems(
        [client("srv-1", measurement(disk_percent=96.0))], NOW)

    assert before[0]["text"] != after[0]["text"]
    assert before[0]["key"] == after[0]["key"]


def test_key_changes_from_soft_to_hard():
    # If a warning becomes an alarm, that is a new problem.
    soft = current_problems(
        [client("srv-1", measurement(disk_percent=85.0))], NOW)
    hard = current_problems(
        [client("srv-1", measurement(disk_percent=95.0))], NOW)

    assert soft[0]["key"] != hard[0]["key"]


def test_key_differs_per_metric():
    last = measurement(disk_percent=95.5, ram_percent=97.0)

    problems = current_problems([client("srv-1", last)], NOW)

    keys = [problem["key"] for problem in problems]
    assert len(keys) == len(set(keys))


def test_key_for_offline():
    clients = [client("pc-old", measurement("2026-12-10T03:00:00"))]

    problems = current_problems(clients, NOW)

    assert problems[0]["key"] == "pc-old|offline|offline"
