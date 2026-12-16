"""Tests for the detail page: preparation (display.py) and page (app.py)."""

import json
from datetime import datetime, timedelta

from src.common.levels import HARD
from src.frontend.app import create_app
from src.frontend.data.datasource import AuthError, MockDataSource
from src.frontend.logic.detail import (
    DEFAULT_RANGE,
    MAX_POINTS,
    build_charts,
    build_detail,
    build_table_rows,
    choose_range,
    find_client,
    measurements_in_range,
    thin_out,
)

NOW = datetime(2026, 12, 10, 9, 5, 0)


def fixed_clock():
    """Fake for the clock: always returns NOW."""
    return NOW


def measurement(timestamp="2026-12-10T09:00:00", disk_percent=50.0,
                temperature_celsius=None):
    """Builds a measurement in which all values are in the green zone."""
    return {
        "timestamp": timestamp,
        "disk_percent": disk_percent,
        "process_count": 100,
        "cpu_percent": 10.0,
        "ram_percent": 20.0,
        "temperature_celsius": temperature_celsius,
    }


def ago(minutes):
    """Returns the time of so many minutes ago as text."""
    return (NOW - timedelta(minutes=minutes)).isoformat()


def client(measurements, client_id="pc-1"):
    """Builds a client as get_clients() returns it."""
    last = measurements[-1] if measurements else None
    return {"id": client_id, "hostname": client_id,
            "operating_system": "Linux", "last_measurement": last}


# --- Range ---

def test_known_range_stays():
    assert choose_range("7d") == "7d"


def test_unknown_range_becomes_the_default():
    # Anyone can change the address, e.g. ?range=nonsense.
    assert choose_range("nonsense") == DEFAULT_RANGE
    assert choose_range("") == DEFAULT_RANGE


def test_only_measurements_in_the_range():
    history = [measurement(ago(120)), measurement(ago(60)), measurement(ago(5))]

    in_range = measurements_in_range(history, NOW, timedelta(hours=1))

    assert [m["timestamp"] for m in in_range] == [ago(60), ago(5)]


# --- thin_out ---

def test_few_measurements_all_stay():
    measurements = [measurement(ago(i)) for i in range(10)]

    assert thin_out(measurements, max_points=10) == measurements


def test_many_measurements_are_thinned_out():
    measurements = [measurement(ago(i)) for i in range(1000, 0, -1)]

    result = thin_out(measurements, max_points=MAX_POINTS)

    assert len(result) <= MAX_POINTS
    assert result[0] is measurements[0]


def test_the_newest_measurement_is_always_included():
    # 10 measurements, at most 4: step 3 takes 0, 3, 6, 9. With 11 the last
    # one (10) would be missing and must be added.
    measurements = list(range(11))

    result = thin_out(measurements, max_points=4)

    assert result[-1] == 10
    assert len(result) <= 4


# --- build_charts ---

def test_charts_have_timestamps_and_one_series_per_metric():
    data = build_charts([measurement("2026-12-10T08:55:00"),
                         measurement("2026-12-10T09:00:00")])

    assert data["timestamps"] == ["12-10 08:55", "12-10 09:00"]
    names = [series["name"] for series in data["series"]]
    assert names == ["CPU", "RAM", "Disk", "Processes", "Temperature"]


def test_series_contains_values_and_thresholds():
    data = build_charts([measurement(disk_percent=95.5)])

    disk = data["series"][2]
    assert disk["values"] == [95.5]
    assert disk["soft_limit"] == 80
    assert disk["hard_limit"] == 90
    assert disk["unit"] == "%"


def test_missing_values_stay_none_and_not_zero():
    # None becomes null in JSON. Chart.js shows a gap there. A 0, on the
    # other hand, would draw a wrong drop to 0 °C.
    data = build_charts([measurement(temperature_celsius=None),
                         measurement(temperature_celsius=55.0)])

    temperature = data["series"][4]
    assert temperature["values"] == [None, 55.0]
    assert temperature["has_values"] is True
    assert temperature["soft_limit"] is None


def test_series_without_any_values():
    data = build_charts([measurement(temperature_celsius=None)])

    assert data["series"][4]["has_values"] is False


def test_chart_data_can_be_written_as_json():
    # The template writes it into the page with |tojson.
    json.dumps(build_charts([measurement()]))


# --- Table and build_detail ---

def test_table_newest_first():
    rows = build_table_rows([measurement("2026-12-10T08:55:00"),
                             measurement("2026-12-10T09:00:00")])

    assert [row["timestamp"] for row in rows] == [
        "2026-12-10 09:00", "2026-12-10 08:55"]
    assert len(rows[0]["cells"]) == 5


def test_table_at_most_count_rows():
    measurements = [measurement(ago(i)) for i in range(30, 0, -1)]

    assert len(build_table_rows(measurements, count=20)) == 20


def test_detail_with_problem():
    history = [measurement(ago(10)), measurement(ago(5), disk_percent=95.5)]

    detail = build_detail(client(history), history, NOW, "24h")

    assert detail["header"]["status_text"] == "hard: Disk"
    assert [p["level"] for p in detail["problems"]] == [HARD]
    assert detail["measurement_count"] == 2
    assert detail["range_text"] == "24 hours"


def test_detail_marks_the_chosen_range():
    detail = build_detail(client([]), [], NOW, "7d")

    active = [e["code"] for e in detail["range_choice"] if e["active"]]
    assert active == ["7d"]


def test_find_client():
    clients = [client([], "a"), client([], "b")]

    assert find_client(clients, "b")["id"] == "b"
    assert find_client(clients, "c") is None


# --- The detail page in the browser ---

def build_test_client(tmp_path, clients):
    """Creates mock data and returns the test client of Flask."""
    path = tmp_path / "mock_data.json"
    path.write_text(json.dumps({"clients": clients}), encoding="utf-8")
    return create_app(MockDataSource(path), fixed_clock).test_client()


def mock_client(client_id, measurements):
    """Builds a client in the format of mock_data.json."""
    return {"id": client_id, "hostname": client_id,
            "operating_system": "Linux", "measurements": measurements}


def test_detail_page_shows_history(tmp_path):
    clients = [mock_client("pc-1", [measurement(ago(10)), measurement(ago(5))])]

    response = build_test_client(tmp_path, clients).get("/clients/pc-1")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "<h1>pc-1</h1>" in html
    assert 'id="history-data"' in html
    assert "/static/vendor/chart.umd.min.js" in html
    assert "/static/history.js" in html
    assert "2 measurements" in html


def test_detail_page_with_range_from_the_address(tmp_path):
    # The measurement is 2 hours old: included in 24 hours, not in 1 hour.
    clients = [mock_client("pc-1", [measurement(ago(120))])]
    test_client = build_test_client(tmp_path, clients)

    html_1h = test_client.get("/clients/pc-1?range=1h").get_data(as_text=True)
    html_24h = test_client.get("/clients/pc-1?range=24h").get_data(as_text=True)

    assert "No measurements in the last 1 hour" in html_1h
    assert 'id="history-data"' not in html_1h
    assert "1 measurements in the last 24 hours" in html_24h


def test_detail_page_unknown_client_is_404(tmp_path):
    response = build_test_client(tmp_path, []).get("/clients/does-not-exist")

    assert response.status_code == 404
    assert "Not found" in response.get_data(as_text=True)


def test_detail_page_with_slash_in_the_id(tmp_path):
    # The link from the overview (detail_url) must arrive here too.
    clients = [mock_client("pc lab/1", [measurement(ago(5))])]

    response = build_test_client(tmp_path, clients).get("/clients/pc%20lab/1")

    assert response.status_code == 200


def test_chart_data_cannot_smuggle_in_a_script(tmp_path):
    # |tojson escapes < and >. Otherwise a hostname like
    # "</script><script>..." could leave the JSON and run code.
    name = "</script><script>alert(1)</script>"
    clients = [mock_client(name, [measurement(ago(5))])]
    test_client = build_test_client(tmp_path, clients)

    html = test_client.get("/clients/" + name.replace("/", "%2F")) \
        .get_data(as_text=True)

    assert "<script>alert(1)</script>" not in html


def test_included_mock_data_has_detail_pages():
    test_client = create_app(MockDataSource(), fixed_clock).test_client()

    for entry in MockDataSource().get_clients():
        response = test_client.get("/clients/" + entry["id"])
        assert response.status_code == 200, entry["id"]


def test_chart_script_is_delivered(tmp_path):
    test_client = build_test_client(tmp_path, [])

    for file in ["history.js", "vendor/chart.umd.min.js"]:
        response = test_client.get("/static/" + file)
        assert response.status_code == 200, file
        response.close()


# --- Operation: /status, headers, errors ---

def test_status_without_backend():
    class BrokenSource:
        def get_clients(self):
            raise AssertionError("/status must not ask the backend")

    response = create_app(BrokenSource(), fixed_clock).test_client() \
        .get("/status")

    assert response.status_code == 200
    assert response.get_json()["status"] == "OK"


def test_security_headers_with_every_response(tmp_path):
    response = build_test_client(tmp_path, []).get("/")

    assert "script-src 'self'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_wrong_key_shows_its_own_message():
    class RejectingBackend:
        def get_clients(self):
            raise AuthError("401")

    test_client = create_app(RejectingBackend(), fixed_clock).test_client()

    page = test_client.get("/")
    alarms = test_client.get("/alarms.json")

    assert page.status_code == 502
    assert "read key" in page.get_data(as_text=True)
    # alarm.js only understands JSON, in case of an error too.
    assert alarms.status_code == 502
    assert alarms.mimetype == "application/json"
