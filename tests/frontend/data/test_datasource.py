"""Tests for src/frontend/datasource.py."""

import json

import pytest

from src.frontend.data.datasource import (
    ApiDataSource,
    AuthError,
    BackendError,
    CachingDataSource,
    MockDataSource,
    get_json_over_http,
)


def write_mock_file(tmp_path, clients):
    """Creates a mock file in tmp_path and returns its path."""
    path = tmp_path / "mock_data.json"
    path.write_text(json.dumps({"clients": clients}), encoding="utf-8")
    return path


def measurement(timestamp, disk_percent=50.0):
    """Builds a measurement with fixed values, only timestamp and disk can be chosen."""
    return {
        "timestamp": timestamp,
        "disk_percent": disk_percent,
        "process_count": 100,
        "cpu_percent": 10.0,
        "ram_percent": 20.0,
        "temperature_celsius": None,
    }


def test_get_clients_returns_the_last_measurement(tmp_path):
    path = write_mock_file(tmp_path, [{
        "id": "pc-1",
        "hostname": "pc-1",
        "operating_system": "Windows",
        "measurements": [
            measurement("2026-12-10T09:00:00", 60.0),
            measurement("2026-12-10T09:05:00", 65.0),
        ],
    }])

    clients = MockDataSource(path).get_clients()

    assert len(clients) == 1
    assert clients[0]["hostname"] == "pc-1"
    assert clients[0]["operating_system"] == "Windows"
    assert clients[0]["last_measurement"]["disk_percent"] == 65.0


def test_last_measurement_is_the_newest_even_in_wrong_order(tmp_path):
    path = write_mock_file(tmp_path, [{
        "id": "pc-1",
        "hostname": "pc-1",
        "operating_system": "Windows",
        "measurements": [
            measurement("2026-12-10T09:05:00", 65.0),
            measurement("2026-12-10T09:00:00", 60.0),
        ],
    }])

    clients = MockDataSource(path).get_clients()

    assert clients[0]["last_measurement"]["timestamp"] == "2026-12-10T09:05:00"


def test_client_without_measurements_has_no_last_measurement(tmp_path):
    path = write_mock_file(tmp_path, [{
        "id": "pc-new",
        "hostname": "pc-new",
        "operating_system": "Linux",
        "measurements": [],
    }])

    clients = MockDataSource(path).get_clients()

    assert clients[0]["last_measurement"] is None


def test_get_history_returns_measurements_sorted_by_time(tmp_path):
    path = write_mock_file(tmp_path, [{
        "id": "pc-1",
        "hostname": "pc-1",
        "operating_system": "Windows",
        "measurements": [
            measurement("2026-12-10T09:10:00"),
            measurement("2026-12-10T09:00:00"),
            measurement("2026-12-10T09:05:00"),
        ],
    }])

    history = MockDataSource(path).get_history("pc-1")

    timestamps = [entry["timestamp"] for entry in history]
    assert timestamps == [
        "2026-12-10T09:00:00",
        "2026-12-10T09:05:00",
        "2026-12-10T09:10:00",
    ]


def test_get_history_for_client_without_measurements_is_empty(tmp_path):
    path = write_mock_file(tmp_path, [{
        "id": "pc-new",
        "hostname": "pc-new",
        "operating_system": "Linux",
        "measurements": [],
    }])

    assert MockDataSource(path).get_history("pc-new") == []


def test_get_history_with_unknown_id_raises_keyerror(tmp_path):
    path = write_mock_file(tmp_path, [])

    with pytest.raises(KeyError):
        MockDataSource(path).get_history("does-not-exist")


def test_included_mock_data_can_be_read():
    clients = MockDataSource().get_clients()

    ids = [client["id"] for client in clients]
    assert len(ids) == len(set(ids)), "Client IDs must be unique"
    assert len(clients) >= 7


# --- ApiDataSource -------------------------------------------------------

class FakeBackend:
    """Fake for get_json_over_http: answers each URL with fixed data."""

    def __init__(self, answers):
        # answers: {"/clients": (200, [...]), ...}
        self.answers = answers
        self.requests = []

    def __call__(self, url, key):
        # __call__ makes the object callable like a function. That way it can
        # remember which URLs were requested.
        self.requests.append((url, key))
        path = url.removeprefix("http://backend.test")
        return self.answers[path]


def test_api_get_clients_returns_the_answer_of_the_backend():
    # Backend and frontend use the same field names (docs/API.md), so the
    # answer is passed on unchanged.
    clients = [{"id": "pc-1", "hostname": "pc-1-host",
                "operating_system": "Linux", "last_measurement": None}]
    backend = FakeBackend({"/clients": (200, clients)})
    source = ApiDataSource("http://backend.test", "read-key", backend)

    assert source.get_clients() == clients
    assert backend.requests == [("http://backend.test/clients", "read-key")]


def test_api_slash_at_the_end_of_the_address_does_not_matter():
    backend = FakeBackend({"/clients": (200, [])})
    source = ApiDataSource("http://backend.test/", "k", backend)

    source.get_clients()

    assert backend.requests[0][0] == "http://backend.test/clients"


def test_api_get_history_returns_measurements():
    history = [measurement("2026-12-10T09:00:00")]
    backend = FakeBackend({"/clients/pc-1/measurements": (200, history)})
    source = ApiDataSource("http://backend.test", "k", backend)

    assert source.get_history("pc-1") == history


def test_api_client_id_is_encoded_for_the_url():
    backend = FakeBackend({"/clients/pc%201%2Fa/measurements": (200, [])})
    source = ApiDataSource("http://backend.test", "k", backend)

    assert source.get_history("pc 1/a") == []


def test_api_unknown_client_is_keyerror_as_with_mock():
    backend = FakeBackend({"/clients/gone/measurements": (404, None)})
    source = ApiDataSource("http://backend.test", "k", backend)

    with pytest.raises(KeyError):
        source.get_history("gone")


def test_api_wrong_key_is_backend_error():
    backend = FakeBackend({"/clients": (401, None)})
    source = ApiDataSource("http://backend.test", "wrong", backend)

    with pytest.raises(BackendError, match="401"):
        source.get_clients()


def test_api_backend_without_database_is_backend_error():
    backend = FakeBackend({"/clients/pc-1/measurements": (503, None)})
    source = ApiDataSource("http://backend.test", "k", backend)

    with pytest.raises(BackendError, match="503"):
        source.get_history("pc-1")


def test_backend_that_is_not_running_is_backend_error():
    # No server ever runs on port 1. The connection is refused at once.
    with pytest.raises(BackendError, match="unreachable"):
        get_json_over_http("http://127.0.0.1:1/clients", "k")


def test_api_wrong_key_is_auth_error():
    # AuthError is a BackendError (test above), but more specific: the page
    # can then say "check the key" instead of "reload later".
    backend = FakeBackend({"/clients/pc-1/measurements": (403, None)})
    source = ApiDataSource("http://backend.test", "wrong", backend)

    with pytest.raises(AuthError, match="MOWATO_READ_KEY"):
        source.get_history("pc-1")


# --- CachingDataSource ---------------------------------------------------

class CountingDataSource:
    """Fake: counts how often it is asked."""

    def __init__(self):
        self.client_requests = 0
        self.history_requests = []
        self.error = None

    def get_clients(self):
        self.client_requests += 1
        if self.error is not None:
            raise self.error
        return [{"id": "pc-1", "number": self.client_requests}]

    def get_history(self, client_id):
        self.history_requests.append(client_id)
        if client_id == "gone":
            raise KeyError(client_id)
        return [client_id]


class SettableClock:
    """Fake for time.monotonic: the test moves the time forward itself."""

    def __init__(self):
        self.seconds = 1000.0

    def __call__(self):
        return self.seconds


def test_cache_asks_only_once_within_the_period():
    inner = CountingDataSource()
    clock = SettableClock()
    source = CachingDataSource(inner, 5, clock)

    first = source.get_clients()
    clock.seconds += 4.9
    second = source.get_clients()

    assert inner.client_requests == 1
    assert first == second


def test_cache_asks_again_after_the_period():
    inner = CountingDataSource()
    clock = SettableClock()
    source = CachingDataSource(inner, 5, clock)

    source.get_clients()
    clock.seconds += 5
    new = source.get_clients()

    assert inner.client_requests == 2
    assert new[0]["number"] == 2


def test_cache_remembers_the_history_per_client():
    inner = CountingDataSource()
    source = CachingDataSource(inner, 5, SettableClock())

    source.get_history("pc-1")
    source.get_history("pc-2")
    source.get_history("pc-1")

    assert inner.history_requests == ["pc-1", "pc-2"]
    assert source.get_history("pc-2") == ["pc-2"]


def test_cache_does_not_remember_errors():
    # If the backend is gone for a moment, the next request should try again
    # instead of repeating the error for a few seconds.
    inner = CountingDataSource()
    source = CachingDataSource(inner, 5, SettableClock())
    inner.error = BackendError("gone")

    with pytest.raises(BackendError):
        source.get_clients()
    inner.error = None
    source.get_clients()

    assert inner.client_requests == 2


def test_cache_passes_on_keyerror():
    source = CachingDataSource(CountingDataSource(), 5, SettableClock())

    with pytest.raises(KeyError):
        source.get_history("gone")
