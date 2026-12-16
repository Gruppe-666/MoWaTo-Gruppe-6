"""Tests for web/: the pages in the browser, through the test client of Flask."""

import json

from src.frontend.app import create_app
from src.frontend.data.datasource import MockDataSource
from src.frontend.logic.display import NOT_AVAILABLE
from tests.frontend.helpers import (
    build_test_client,
    fixed_clock,
    measurement,
    mock_client,
    problem_list,
    table_body,
)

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
