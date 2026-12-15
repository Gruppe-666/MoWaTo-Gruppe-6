"""Tests for the overview: preparation (display.py) and page (app.py)."""

import json
from datetime import datetime, timedelta

from src.client.alarm import HARD, OK, SOFT
from src.frontend.app import (
    MOCK_NOW,
    build_data_source,
    clock_for,
    create_app,
)
from src.frontend.config import Config
from src.frontend.datasource import (
    ApiDataSource,
    BackendError,
    CachingDataSource,
    MockDataSource,
)
from src.frontend.display import (
    APPEARANCE,
    NOT_AVAILABLE,
    alarm_messages,
    bar_width,
    build_cell,
    build_overview,
    build_test_alarm,
    build_tiles,
    current_problems,
    detail_url,
    format_age,
    format_duration,
    format_timestamp,
    format_value,
    summary,
)
from src.frontend.status import NO_DATA, OFFLINE, measurement_status

# A fixed "current time" for all tests, so that they always give the same result.
NOW = datetime(2026, 12, 10, 9, 5, 0)


def fixed_clock():
    """Fake for the clock: always returns NOW."""
    return NOW


def measurement(timestamp="2026-12-10T09:00:00", disk_percent=50.0,
                process_count=100, cpu_percent=10.0, ram_percent=20.0,
                temperature_celsius=None):
    """Builds a measurement in which all values are in the green zone."""
    return {
        "timestamp": timestamp,
        "disk_percent": disk_percent,
        "process_count": process_count,
        "cpu_percent": cpu_percent,
        "ram_percent": ram_percent,
        "temperature_celsius": temperature_celsius,
    }


def client(hostname, last_measurement):
    """Builds a client as get_clients() returns it."""
    return {
        "id": hostname,
        "hostname": hostname,
        "operating_system": "Windows",
        "last_measurement": last_measurement,
    }


def build_test_client(tmp_path, clients):
    """Creates mock data in tmp_path and returns the test client of Flask."""
    path = tmp_path / "mock_data.json"
    path.write_text(json.dumps({"clients": clients}), encoding="utf-8")
    app = create_app(MockDataSource(path), fixed_clock)
    return app.test_client()


def mock_client(hostname, measurements):
    """Builds a client in the format of mock_data.json (with all measurements)."""
    return {"id": hostname, "hostname": hostname,
            "operating_system": "Linux", "measurements": measurements}


def section(html, start, end):
    """Returns the part of the HTML between start and end."""
    # Legend, problem list and table partly contain the same classes and
    # texts. A test that searches the whole page would therefore often always
    # be green. So the tests look into one section on purpose.
    return html.split(start)[1].split(end)[0]


def table_body(html):
    """Returns only the content of the table (<tbody>)."""
    return section(html, "<tbody>", "</tbody>")


def problem_list(html):
    """Returns only the section 'Current problems'."""
    return section(html, 'id="title-problems"', 'id="title-clients"')


# --- format_timestamp and format_value ---

def test_timestamp_is_formatted_year_first():
    assert format_timestamp(measurement("2026-12-10T09:00:00")) == \
        "2026-12-10 09:00"


def test_without_measurement_it_says_no_data():
    assert format_timestamp(None) == NO_DATA


def test_decimal_number_gets_one_decimal_place():
    assert format_value(95.5, "%") == "95.5 %"


def test_integer_without_decimal_place():
    assert format_value(322, "") == "322"


def test_missing_value_is_not_available_and_not_zero():
    assert format_value(None, "%") == NOT_AVAILABLE


def test_zero_is_a_real_value():
    # 0 is a valid value and must not count as "missing".
    assert format_value(0.0, "%") == "0.0 %"


# --- format_duration and format_age ---

def test_less_than_a_minute_is_just_now():
    assert format_age(NOW - timedelta(seconds=59), NOW) == "just now"


def test_exactly_one_minute():
    assert format_age(NOW - timedelta(minutes=1), NOW) == "1 min ago"


def test_59_minutes_are_still_minutes():
    assert format_age(NOW - timedelta(minutes=59), NOW) == "59 min ago"


def test_60_minutes_are_one_hour():
    assert format_age(NOW - timedelta(minutes=60), NOW) == "1 h ago"


def test_started_hours_are_rounded_down():
    six_hours_five_minutes_ago = NOW - timedelta(hours=6, minutes=5)

    assert format_age(six_hours_five_minutes_ago, NOW) == "6 h ago"


def test_one_day_and_several_days():
    assert format_duration(NOW - timedelta(days=1), NOW) == "1 day"
    assert format_duration(NOW - timedelta(days=3), NOW) == "3 days"


def test_timestamp_in_the_future_is_just_now():
    assert format_age(NOW + timedelta(minutes=10), NOW) == "just now"


# --- bar_width and build_cell ---

def test_bar_for_percent_is_the_value():
    assert bar_width("disk_percent", 72.4) == 72


def test_bar_for_processes_relative_to_the_hard_limit():
    # The hard limit for the process count is 400, so 200 is half.
    assert bar_width("process_count", 200) == 50


def test_bar_is_at_most_full():
    assert bar_width("process_count", 800) == 100


def test_without_thresholds_there_is_no_bar():
    assert bar_width("temperature_celsius", 62.0) is None


def test_without_value_there_is_no_bar():
    assert bar_width("cpu_percent", None) is None


def test_cell_above_the_hard_limit():
    last = measurement(disk_percent=95.5)

    cell = build_cell("disk_percent", last, measurement_status(last))

    assert cell == {
        "text": "95.5 %",
        "missing": False,
        "css_class": "value-hard",
        "symbol": APPEARANCE[HARD]["symbol"],
        "bar": 96,
    }


def test_cell_exactly_at_the_soft_limit_is_ok_without_symbol():
    last = measurement(disk_percent=80.0)

    cell = build_cell("disk_percent", last, measurement_status(last))

    assert cell["css_class"] == "value-ok"
    assert cell["symbol"] == ""


def test_cell_with_missing_value():
    last = measurement(temperature_celsius=None)

    cell = build_cell("temperature_celsius", last, measurement_status(last))

    assert cell["text"] == NOT_AVAILABLE
    assert cell["missing"] is True
    assert cell["bar"] is None


def test_cell_without_measurement():
    cell = build_cell("cpu_percent", None, {})

    assert cell["text"] == NOT_AVAILABLE
    assert cell["css_class"] == "value-unrated"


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


def test_sound_for_hard_and_offline():
    clients = [
        client("a-old", measurement("2026-12-10T03:00:00")),
        client("c-hard", measurement(disk_percent=95.5)),
    ]

    messages = alarm_messages(current_problems(clients, NOW))

    assert [message["level"] for message in messages] == [HARD, OFFLINE]


def test_no_sound_for_soft():
    clients = [client("b-soft", measurement(ram_percent=88.0))]

    assert alarm_messages(current_problems(clients, NOW)) == []


def test_alarm_message_contains_only_what_the_browser_needs():
    clients = [client("srv-1", measurement(disk_percent=95.5))]

    messages = alarm_messages(current_problems(clients, NOW))

    assert messages == [{
        "key": "srv-1|disk_percent|hard",
        "hostname": "srv-1",
        "level": HARD,
        "text": "Disk 95.5 % (hard limit 90 %)",
    }]


# --- Appearance of the levels ---

def test_every_level_has_symbol_and_class():
    for level in [OK, SOFT, HARD, OFFLINE, NO_DATA]:
        assert APPEARANCE[level]["symbol"] != ""
        assert APPEARANCE[level]["css_class"].startswith("level-")


def test_levels_can_be_told_apart_without_colour_too():
    # Colour alone is not enough (colour blindness): every level needs a
    # symbol of its own.
    symbols = [entry["symbol"] for entry in APPEARANCE.values()]

    assert len(symbols) == len(set(symbols))


# --- Choosing data source and clock ---

def test_mock_config_gives_mock_data_source():
    source = build_data_source(Config(cache_seconds=0))

    assert isinstance(source, MockDataSource)


def test_api_config_gives_api_data_source():
    config = Config(
        data_source="api", backend_url="http://backend.test:5001",
        read_key="read-key-0123456789", cache_seconds=0)

    source = build_data_source(config)

    assert isinstance(source, ApiDataSource)
    assert source.base_url == "http://backend.test:5001"
    assert source.key == "read-key-0123456789"


def test_with_cache_the_data_source_is_wrapped():
    source = build_data_source(Config(cache_seconds=5))

    assert isinstance(source, CachingDataSource)
    assert isinstance(source.inner, MockDataSource)
    assert source.seconds == 5


def test_unreachable_backend_shows_hint_with_503():
    class GoneBackend:
        """Data source whose backend does not answer."""

        def get_clients(self):
            raise BackendError("Connection refused")

    test_client = create_app(GoneBackend(), fixed_clock).test_client()

    page = test_client.get("/")
    alarms = test_client.get("/alarms.json")

    assert page.status_code == 503
    assert "backend cannot be reached" in page.get_data(as_text=True)
    assert alarms.status_code == 503


def test_mock_data_source_gets_a_fixed_clock():
    clock = clock_for(Config(data_source="mock"))

    assert clock() == MOCK_NOW


def test_api_data_source_gets_the_real_clock():
    clock = clock_for(Config(data_source="api"))

    # == instead of is: datetime.now is a new object at every access, but
    # it means the same method.
    assert clock == datetime.now


# --- The page in the browser (through the test client of Flask) ---

def test_start_page_shows_all_hostnames(tmp_path):
    clients = [mock_client("pc-1", [measurement()]), mock_client("srv-1", [])]

    response = build_test_client(tmp_path, clients).get("/")

    assert response.status_code == 200
    table = table_body(response.get_data(as_text=True))
    assert "pc-1" in table
    assert "srv-1" in table


def test_start_page_without_clients_shows_hint(tmp_path):
    html = build_test_client(tmp_path, []).get("/").get_data(as_text=True)

    assert "No clients yet." in html
    assert "No problems" in html


def test_page_shows_problem_with_reason(tmp_path):
    clients = [mock_client("srv-1", [measurement(disk_percent=95.5)])]

    html = build_test_client(tmp_path, clients).get("/").get_data(as_text=True)

    assert "Disk 95.5 % (hard limit 90 %)" in problem_list(html)
    assert "No problems" not in html
    table = table_body(html)
    assert 'class="badge level-hard"' in table
    assert "hard: Disk" in table


def test_ok_client_is_not_marked_as_hard(tmp_path):
    clients = [mock_client("pc-1", [measurement()])]

    html = build_test_client(tmp_path, clients).get("/").get_data(as_text=True)

    table = table_body(html)
    assert 'class="badge level-ok"' in table
    assert "level-hard" not in table
    assert "No problems" in problem_list(html)


def test_page_shows_missing_values_as_not_available(tmp_path):
    clients = [mock_client("pc-1", [measurement(temperature_celsius=None)])]

    html = build_test_client(tmp_path, clients).get("/").get_data(as_text=True)

    assert NOT_AVAILABLE in table_body(html)


def test_page_shows_exact_date_as_tooltip(tmp_path):
    clients = [mock_client("pc-1", [measurement()])]

    html = build_test_client(tmp_path, clients).get("/").get_data(as_text=True)

    assert 'title="2026-12-10 09:00"' in table_body(html)


def test_hostname_is_link_to_the_detail_page(tmp_path):
    clients = [mock_client("pc-1", [measurement()])]

    html = build_test_client(tmp_path, clients).get("/").get_data(as_text=True)

    # Only check the link target, not every character of the tag: otherwise
    # the test already breaks when someone adds a CSS class.
    assert 'href="/clients/pc-1"' in table_body(html)


def test_offline_client_has_grey_row(tmp_path):
    clients = [mock_client("pc-old", [measurement("2026-12-10T03:00:00")])]

    html = build_test_client(tmp_path, clients).get("/").get_data(as_text=True)

    assert '<tr class="row-level-offline">' in table_body(html)
    assert "offline for 6 h" in problem_list(html)


def test_html_in_the_hostname_is_not_run(tmp_path):
    clients = [mock_client("<script>alert(1)</script>", [])]

    html = build_test_client(tmp_path, clients).get("/").get_data(as_text=True)

    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_stylesheet_is_delivered(tmp_path):
    test_client = build_test_client(tmp_path, [])

    response = test_client.get("/static/style.css")

    assert response.status_code == 200
    assert ".level-hard" in response.get_data(as_text=True)
    response.close()


# --- Alarm sound: /alarms.json and alarm.js ---

def test_alarms_json_delivers_hard_alarm(tmp_path):
    clients = [mock_client("srv-1", [measurement(disk_percent=95.5)])]

    response = build_test_client(tmp_path, clients).get("/alarms.json")

    assert response.status_code == 200
    assert response.mimetype == "application/json"
    alarms = response.get_json()["alarms"]
    assert [alarm["key"] for alarm in alarms] == ["srv-1|disk_percent|hard"]


def test_alarms_json_without_problems_is_an_empty_list(tmp_path):
    clients = [mock_client("pc-1", [measurement()])]

    response = build_test_client(tmp_path, clients).get("/alarms.json")

    assert response.get_json() == {"alarms": []}


def test_alarms_json_reads_the_data_again_at_every_request(tmp_path):
    # This is how a new alarm arrives: the data changes while the page is
    # open, and the next request delivers it.
    test_client = build_test_client(tmp_path, [mock_client("pc-1", [measurement()])])
    before = test_client.get("/alarms.json").get_json()["alarms"]
    new_data = {"clients": [
        mock_client("pc-1", [measurement(disk_percent=95.5)])]}
    path = tmp_path / "mock_data.json"
    path.write_text(json.dumps(new_data), encoding="utf-8")

    after = test_client.get("/alarms.json").get_json()["alarms"]

    assert before == []
    assert len(after) == 1


def test_start_page_includes_alarm_script_and_button(tmp_path):
    html = build_test_client(tmp_path, []).get("/").get_data(as_text=True)

    assert "/static/alarm.js" in html
    assert 'id="sound-button"' in html
    assert 'data-url="/alarms.json"' in html


def test_alarm_script_is_delivered(tmp_path):
    test_client = build_test_client(tmp_path, [])

    response = test_client.get("/static/alarm.js")

    assert response.status_code == 200
    assert "function playSound" in response.get_data(as_text=True)
    response.close()


# --- Test alarm for demonstrations ---

class OtherDataSource:
    """Fake for a data source without mock data, e.g. the API."""

    def get_clients(self):
        """Returns no clients, the test does not need more."""
        return []


def build_test_client_without_mock():
    """Returns the test client of an app that does not use mock data."""
    app = create_app(OtherDataSource(), fixed_clock)
    return app.test_client()


def test_build_test_alarm():
    assert build_test_alarm(3) == {
        "key": "demo-pc|test-alarm|3",
        "hostname": "demo-pc",
        "level": HARD,
        "text": "Test alarm no. 3 (demo only)",
    }


def test_test_alarm_can_be_switched_off_explicitly(tmp_path):
    # main() switches the test alarm through the configuration, not through
    # the class of the data source. In production that is wrapped anyway.
    app = create_app(MockDataSource(), fixed_clock, with_test_alarm=False)

    response = app.test_client().post("/demo/test-alarm")

    assert response.status_code == 404


def test_test_alarm_comes_along_with_alarms_json(tmp_path):
    test_client = build_test_client(tmp_path, [mock_client("pc-1", [measurement()])])

    response = test_client.post("/demo/test-alarm")

    assert response.status_code == 201
    alarms = test_client.get("/alarms.json").get_json()["alarms"]
    assert [alarm["key"] for alarm in alarms] == ["demo-pc|test-alarm|1"]


def test_every_test_alarm_has_a_new_key(tmp_path):
    # Otherwise only the first click would beep.
    test_client = build_test_client(tmp_path, [])

    test_client.post("/demo/test-alarm")
    test_client.post("/demo/test-alarm")

    alarms = test_client.get("/alarms.json").get_json()["alarms"]
    assert [alarm["key"] for alarm in alarms] == [
        "demo-pc|test-alarm|1", "demo-pc|test-alarm|2"]


def test_test_alarm_comes_after_real_alarms(tmp_path):
    clients = [mock_client("srv-1", [measurement(disk_percent=95.5)])]
    test_client = build_test_client(tmp_path, clients)

    test_client.post("/demo/test-alarm")

    alarms = test_client.get("/alarms.json").get_json()["alarms"]
    assert [alarm["hostname"] for alarm in alarms] == ["srv-1", "demo-pc"]


def test_test_alarm_not_by_get(tmp_path):
    # GET must not change anything. 405 means: method not allowed.
    test_client = build_test_client(tmp_path, [])

    response = test_client.get("/demo/test-alarm")

    assert response.status_code == 405
    assert test_client.get("/alarms.json").get_json() == {"alarms": []}


def test_start_page_with_mock_shows_test_alarm_button(tmp_path):
    html = build_test_client(tmp_path, []).get("/").get_data(as_text=True)

    assert 'id="test-alarm-button"' in html
    assert 'data-url="/demo/test-alarm"' in html


def test_without_mock_data_no_test_alarm_button():
    html = build_test_client_without_mock().get("/").get_data(as_text=True)

    assert 'id="test-alarm-button"' not in html
    # The sound button stays: real alarms should still beep.
    assert 'id="sound-button"' in html


def test_without_mock_data_the_test_alarm_address_does_not_exist():
    test_client = build_test_client_without_mock()

    response = test_client.post("/demo/test-alarm")

    assert response.status_code == 404
    assert test_client.get("/alarms.json").get_json() == {"alarms": []}


def test_start_page_with_the_included_mock_data():
    app = create_app(MockDataSource(), fixed_clock)

    html = app.test_client().get("/").get_data(as_text=True)

    table = table_body(html)
    for entry in MockDataSource().get_clients():
        assert entry["hostname"] in table
