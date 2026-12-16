"""Helpers shared by the frontend tests: fixed clock, measurements, clients, HTML sections."""

import json
from datetime import datetime

from src.frontend.app import create_app
from src.frontend.data.datasource import MockDataSource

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
