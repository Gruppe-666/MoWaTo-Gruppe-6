"""Tests for database.py against a real PostgreSQL database.

Almost all tests only run if the environment variable
MOWATO_TEST_DATABASE_URL is set. Otherwise pytest skips them (output "s"
instead of "."). They are marked with @needs_database.

CAUTION: The tests delete the tables clients and measurements before every
test. Never give the URL of a database with real data! How to start an empty
test database with Docker is described in docs/Tests.md.
"""

import os
from datetime import datetime

import psycopg
import pytest

from src.backend.app import create_app
from src.backend.config import Config
from src.backend.db.database import DatabaseUnavailable, PostgresStorage

TEST_URL = os.environ.get("MOWATO_TEST_DATABASE_URL")

# A mark that you write above a test: without a test database it is skipped.
needs_database = pytest.mark.skipif(
    not TEST_URL, reason="MOWATO_TEST_DATABASE_URL is not set")

# No database ever runs on port 1. The connection is refused at once.
URL_WITHOUT_DATABASE = "postgresql://mowato:x@127.0.0.1:1/mowato"


def measurement(timestamp, cpu=35.0, client_id="pc-lab-01"):
    """Builds a valid measurement with a chosen timestamp and CPU value."""
    return {
        "client_id": client_id,
        "hostname": client_id,
        "operating_system": "Linux",
        "timestamp": timestamp,
        "disk_percent": 72.5,
        "process_count": 180,
        "cpu_percent": cpu,
        "ram_percent": 61.2,
        "temperature_celsius": None,
    }


@pytest.fixture
def storage():
    """Returns a storage with empty, freshly created tables."""
    with psycopg.connect(TEST_URL) as connection:
        connection.execute("DROP TABLE IF EXISTS measurements, clients")
    storage = PostgresStorage(TEST_URL)
    storage.create_tables()
    return storage


@needs_database
def test_empty_database_has_no_clients(storage):
    assert storage.get_clients() == []


@needs_database
def test_creating_tables_may_run_several_times(storage):
    storage.create_tables()

    assert storage.get_clients() == []


@needs_database
def test_saved_measurement_is_in_the_history(storage):
    storage.save_measurement(measurement("2026-12-10T09:00:00"))

    history = storage.get_history("pc-lab-01")

    assert history == [{
        "timestamp": "2026-12-10T09:00:00",
        "disk_percent": 72.5,
        "process_count": 180,
        "cpu_percent": 35.0,
        "ram_percent": 61.2,
        "temperature_celsius": None,
    }]


@needs_database
def test_history_is_sorted_by_time(storage):
    storage.save_measurement(measurement("2026-12-10T09:05:00"))
    storage.save_measurement(measurement("2026-12-10T08:55:00"))
    storage.save_measurement(measurement("2026-12-10T09:00:00"))

    timestamps = [m["timestamp"] for m in storage.get_history("pc-lab-01")]

    assert timestamps == ["2026-12-10T08:55:00", "2026-12-10T09:00:00",
                          "2026-12-10T09:05:00"]


@needs_database
def test_clients_only_contain_the_newest_measurement(storage):
    storage.save_measurement(measurement("2026-12-10T09:05:00", cpu=80.0))
    storage.save_measurement(measurement("2026-12-10T08:55:00", cpu=10.0))

    clients = storage.get_clients()

    assert len(clients) == 1
    assert clients[0]["id"] == "pc-lab-01"
    assert clients[0]["operating_system"] == "Linux"
    assert clients[0]["last_measurement"]["cpu_percent"] == 80.0


@needs_database
def test_changed_hostname_is_updated(storage):
    storage.save_measurement(measurement("2026-12-10T09:00:00"))
    new = measurement("2026-12-10T09:05:00")
    new["hostname"] = "pc-lab-01-new"
    storage.save_measurement(new)

    clients = storage.get_clients()

    assert len(clients) == 1
    assert clients[0]["hostname"] == "pc-lab-01-new"


@needs_database
def test_unknown_client_is_keyerror(storage):
    with pytest.raises(KeyError):
        storage.get_history("does-not-exist")


@needs_database
def test_client_without_measurement_has_last_measurement_none(storage):
    with psycopg.connect(TEST_URL) as connection:
        connection.execute(
            "INSERT INTO clients VALUES ('empty', 'empty', 'Linux')")

    assert storage.get_clients()[0]["last_measurement"] is None
    assert storage.get_history("empty") == []


@needs_database
def test_measurement_gets_into_the_database_through_the_api(storage):
    # Integration test: Flask app and real database together.
    config = Config(
        database_url=TEST_URL, client_key="client-0123456789abcdef",
        read_key="read-0123456789abcdef")
    client = create_app(storage, config).test_client()

    response = client.post(
        "/measurements", json=measurement("2026-12-10T09:00:00"),
        headers={"Authorization": "Bearer client-0123456789abcdef"})
    history = client.get(
        "/clients/pc-lab-01/measurements",
        headers={"Authorization": "Bearer read-0123456789abcdef"}).get_json()

    assert response.status_code == 201
    assert history[0]["timestamp"] == "2026-12-10T09:00:00"


@needs_database
def test_test_database_is_reachable(storage):
    assert storage.is_reachable()


@needs_database
def test_old_measurements_are_deleted_new_ones_stay(storage):
    storage.save_measurement(measurement("2026-11-01T12:00:00"))  # 44 days old
    storage.save_measurement(measurement("2026-11-15T12:00:00"))  # exactly 30 days
    storage.save_measurement(measurement("2026-12-14T12:00:00"))  # 1 day old

    deleted = storage.delete_old_measurements(
        30, now=datetime(2026, 12, 15, 12, 0, 0))

    timestamps = [m["timestamp"] for m in storage.get_history("pc-lab-01")]
    assert deleted == 1
    # Exactly 30 days old is not yet "older than 30 days" and stays.
    assert timestamps == ["2026-11-15T12:00:00", "2026-12-14T12:00:00"]


@needs_database
def test_client_stays_when_its_measurements_are_deleted(storage):
    storage.save_measurement(measurement("2026-01-01T12:00:00"))

    storage.delete_old_measurements(30, now=datetime(2026, 12, 15))

    assert storage.get_clients()[0]["last_measurement"] is None


# --- without a database: these tests always run ---------------------------

def test_unreachable_database_reports_false():
    assert not PostgresStorage(URL_WITHOUT_DATABASE).is_reachable()


def test_unreachable_database_raises_its_own_error():
    with pytest.raises(DatabaseUnavailable):
        PostgresStorage(URL_WITHOUT_DATABASE).get_clients()
