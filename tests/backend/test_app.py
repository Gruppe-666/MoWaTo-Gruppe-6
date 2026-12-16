"""Tests for the endpoints in src/backend/app.py.

The file name is not test_app.py because tests/frontend/test_app.py already
exists. Why that is a problem is explained in docs/Tests.md.
"""

import logging

import pytest

from src.backend.app import create_app
from src.backend.config import Config
from src.backend.db.database import DatabaseUnavailable

CLIENT_KEY = "client-key-0123456789"
READ_KEY = "read-key-0123456789"

# Ready-made headers for the requests in the test.
AS_CLIENT = {"Authorization": f"Bearer {CLIENT_KEY}"}
AS_FRONTEND = {"Authorization": f"Bearer {READ_KEY}"}


class FakeStorage:
    """Stand-in for PostgresStorage: keeps everything in a list only."""

    def __init__(self):
        self.measurements = []
        self.reachable = True

    def is_reachable(self):
        return self.reachable

    def save_measurement(self, measurement):
        self.measurements.append(measurement)

    def get_clients(self):
        return [{"id": m["client_id"], "hostname": m["hostname"],
                 "operating_system": m["operating_system"],
                 "last_measurement": None} for m in self.measurements]

    def get_history(self, client_id):
        if client_id != "pc-lab-01":
            raise KeyError(client_id)
        return [{"timestamp": "2026-12-10T09:00:00"}]


class BrokenStorage:
    """Stand-in for a database that is not reachable or crashes."""

    def __init__(self, error):
        self.error = error

    def is_reachable(self):
        return False

    def save_measurement(self, measurement):
        raise self.error

    def get_clients(self):
        raise self.error


@pytest.fixture
def storage():
    return FakeStorage()


@pytest.fixture
def config():
    return Config(database_url="postgresql://test.local/x",
                  client_key=CLIENT_KEY, read_key=READ_KEY)


@pytest.fixture
def client(storage, config):
    # test_client() sends requests directly to the app, without a real server.
    return create_app(storage, config).test_client()


def client_with(storage, config):
    """Builds a test client with a different storage."""
    return create_app(storage, config).test_client()


# --- /status --------------------------------------------------------------

def test_status_answers_ok_without_login(client):
    response = client.get("/status")

    assert response.status_code == 200
    assert response.get_json()["status"] == "OK"


def test_status_reports_503_when_database_is_gone(client, storage):
    storage.reachable = False

    response = client.get("/status")

    assert response.status_code == 503
    assert response.get_json()["status"] == "ERROR"


# --- POST /measurements ---------------------------------------------------

def test_valid_measurement_is_saved(client, storage, measurement):
    response = client.post("/measurements", json=measurement, headers=AS_CLIENT)

    assert response.status_code == 201
    assert storage.measurements == [measurement]


def test_invalid_measurement_is_rejected_and_not_saved(
        client, storage, measurement):
    response = client.post("/measurements",
                           json=measurement | {"cpu_percent": 200},
                           headers=AS_CLIENT)

    assert response.status_code == 400
    assert response.get_json()["errors"] == [
        "cpu_percent must be a number from 0 to 100."]
    assert storage.measurements == []


def test_broken_json_is_rejected(client, storage):
    response = client.post("/measurements", data="{no json",
                           content_type="application/json", headers=AS_CLIENT)

    assert response.status_code == 400
    assert "not valid JSON" in response.get_json()["errors"][0]
    assert storage.measurements == []


def test_measurement_without_login_is_rejected(client, storage, measurement):
    response = client.post("/measurements", json=measurement)

    assert response.status_code == 401
    assert "Authentication missing" in response.get_json()["errors"][0]
    assert storage.measurements == []


def test_measurement_with_wrong_key_is_rejected(client, storage, measurement):
    response = client.post("/measurements", json=measurement,
                           headers={"Authorization": "Bearer wrong"})

    assert response.status_code == 401
    assert storage.measurements == []


def test_read_key_must_not_send_measurements(client, storage, measurement):
    response = client.post("/measurements", json=measurement,
                           headers=AS_FRONTEND)

    assert response.status_code == 401
    assert storage.measurements == []


# --- GET /clients and /clients/<id>/measurements --------------------------

def test_clients_returns_data_of_the_storage(client, measurement):
    client.post("/measurements", json=measurement, headers=AS_CLIENT)

    response = client.get("/clients", headers=AS_FRONTEND)

    assert response.status_code == 200
    assert response.get_json()[0]["id"] == "pc-lab-01"


def test_clients_without_login_is_rejected(client):
    assert client.get("/clients").status_code == 401


def test_client_key_must_not_read(client):
    assert client.get("/clients", headers=AS_CLIENT).status_code == 401


def test_measurements_of_a_known_client(client):
    response = client.get("/clients/pc-lab-01/measurements",
                          headers=AS_FRONTEND)

    assert response.status_code == 200
    assert response.get_json() == [{"timestamp": "2026-12-10T09:00:00"}]


def test_measurements_of_an_unknown_client_is_404(client):
    response = client.get("/clients/does-not-exist/measurements",
                          headers=AS_FRONTEND)

    assert response.status_code == 404
    assert "does-not-exist" in response.get_json()["errors"][0]


def test_measurements_without_login_is_rejected(client):
    assert client.get("/clients/pc-lab-01/measurements").status_code == 401


# --- Errors are answered as JSON ------------------------------------------

def test_unknown_address_is_404_as_json(client):
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert "errors" in response.get_json()


def test_wrong_method_is_405_as_json(client):
    response = client.delete("/measurements", headers=AS_CLIENT)

    assert response.status_code == 405
    assert "errors" in response.get_json()


def test_database_gone_while_saving_is_503(config, measurement):
    storage = BrokenStorage(DatabaseUnavailable("Connection lost"))
    client = client_with(storage, config)

    response = client.post("/measurements", json=measurement, headers=AS_CLIENT)

    assert response.status_code == 503
    # The exact reason ("Connection lost") belongs in the log, not to the client.
    assert response.get_json() == {
        "errors": ["Database currently unavailable."]}


def test_unexpected_error_is_500_and_is_in_the_log(config, caplog):
    storage = BrokenStorage(RuntimeError("Programming error"))
    client = client_with(storage, config)

    # caplog collects the log messages so that the test can check them.
    with caplog.at_level(logging.ERROR, logger="mowato.backend"):
        response = client.get("/clients", headers=AS_FRONTEND)

    assert response.status_code == 500
    assert response.get_json() == {"errors": ["Internal error in the backend."]}
    assert "Programming error" in caplog.text
