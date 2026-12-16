"""Module datasource: provides the frontend with clients and their measurements.

The pages of the frontend never fetch their data directly, but always
through a data source. There are two with the same methods:

- MockDataSource reads made-up data from a JSON file.
- ApiDataSource asks the backend (see docs/API.md).

In addition there is CachingDataSource. It is wrapped around one of the two
and remembers their answers for a few seconds.

See docs/Frontend-Plan.md.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

# The mock data is in the same folder as this module. Path(__file__) is the
# path of this file; so it works no matter which folder you start from.
DEFAULT_MOCK_FILE = Path(__file__).parent / "mock_data.json"


def timestamp_of(measurement):
    """Returns the timestamp of a measurement as datetime."""
    return datetime.fromisoformat(measurement["timestamp"])


def sort_by_time(measurements):
    """Returns the measurements sorted by timestamp, the oldest first."""
    return sorted(measurements, key=timestamp_of)


class MockDataSource:
    """Reads made-up clients and measurements from a JSON file."""

    def __init__(self, path=DEFAULT_MOCK_FILE):
        """Remembers the path. The file is only read when asked."""
        self.path = Path(path)

    def _load_clients(self):
        """Reads the JSON file and returns the list of clients."""
        # The underscore at the start shows: this method is only for internal
        # use. The pages only call get_clients() and get_history(), which
        # also exist in the ApiDataSource.
        with open(self.path, encoding="utf-8") as file:
            data = json.load(file)
        return data["clients"]

    def get_clients(self):
        """Returns all clients with their last measurement."""
        result = []
        for client in self._load_clients():
            measurements = sort_by_time(client["measurements"])
            if measurements:
                last_measurement = measurements[-1]
            else:
                last_measurement = None
            result.append({
                "id": client["id"],
                "hostname": client["hostname"],
                "operating_system": client["operating_system"],
                "last_measurement": last_measurement,
            })
        return result

    def get_history(self, client_id):
        """Returns all measurements of a client, sorted by time."""
        for client in self._load_clients():
            if client["id"] == client_id:
                return sort_by_time(client["measurements"])
        raise KeyError(f"Unknown client ID: {client_id}")


# --- Real data from the backend --------------------------------------------

# The frontend waits at most this many seconds for the backend.
TIMEOUT_SECONDS = 5


class BackendError(Exception):
    """The backend cannot be reached or answers with an error."""


class AuthError(BackendError):
    """The backend rejects the read key (401 or 403)."""
    # A subclass of BackendError: whoever only catches BackendError catches
    # this error too. Whoever looks closer can tell them apart and e.g. show
    # "check the key" instead of "reload later".


# 401 "Unauthorized": no key or a wrong key. 403 "Forbidden": the key is
# known, but is not allowed to do this.
AUTH_STATUS_CODES = (401, 403)


def get_json_over_http(url, key):
    """Requests the URL with GET and returns (status code, JSON data)."""
    request = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {key}",
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        # urlopen raises an error for 4xx/5xx. For us this is a perfectly
        # normal answer with a status code, e.g. 404 for an unknown client.
        return error.code, None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        # No server, wrong address, no answer in time, no JSON.
        raise BackendError(f"Backend unreachable: {error}") from error


class ApiDataSource:
    """Fetches clients and measurements from the backend over HTTP."""

    def __init__(self, base_url, key, get_json=get_json_over_http):
        """Remembers address, read key and the function for requests."""
        # get_json comes from outside, like mail_sender in alarm.py. Tests
        # pass in a fake and so need no real network.
        # rstrip("/"): "http://x/" and "http://x" should work the same.
        self.base_url = base_url.rstrip("/")
        self.key = key
        self.get_json = get_json

    def _get(self, path):
        """Requests a path from the backend and returns (status code, data)."""
        return self.get_json(self.base_url + path, self.key)

    def _check_auth(self, status, path):
        """Raises AuthError if the backend rejects the key."""
        if status in AUTH_STATUS_CODES:
            raise AuthError(
                f"Backend rejects the read key ({status} for {path}). "
                "Check MOWATO_READ_KEY.")

    def get_clients(self):
        """Returns all clients with their last measurement."""
        status, data = self._get("/clients")
        self._check_auth(status, "/clients")
        if status != 200:
            raise BackendError(f"Backend answers /clients with {status}.")
        return data

    def get_history(self, client_id):
        """Returns all measurements of a client, sorted by time."""
        # quote() makes special characters in the ID fit for a URL, e.g.
        # "pc 1" becomes "pc%201". safe="" also encodes "/".
        path = f"/clients/{urllib.parse.quote(client_id, safe='')}/measurements"
        status, data = self._get(path)
        self._check_auth(status, path)
        if status == 404:
            # As with the MockDataSource: an unknown ID gives KeyError.
            raise KeyError(f"Unknown client ID: {client_id}")
        if status != 200:
            raise BackendError(f"Backend answers {path} with {status}.")
        return data


# --- Cache ---------------------------------------------------------------

class CachingDataSource:
    """Remembers the answers of another data source for a short time."""

    # Why? Every open browser asks /alarms.json every few seconds, and every
    # request would ask the backend for /clients. With ten browsers that
    # would be ten identical requests. With the cache, at most one request
    # every few seconds goes to the backend.
    #
    # Pattern "decorator" (wrapper): this class has the same methods as the
    # data source it wraps. The pages notice no difference. That is why it
    # can simply be wrapped around any data source.

    def __init__(self, inner, seconds, clock=time.monotonic):
        """Remembers the wrapped data source and how long answers are valid."""
        # time.monotonic instead of time.time: monotonic only ever moves
        # forward, even if someone changes the system clock. For "how long
        # ago?" that is the right clock. Tests pass in their own clock.
        self.inner = inner
        self.seconds = seconds
        self.clock = clock
        # key -> (time, data). The key is e.g. "clients" or
        # ("history", "pc-1").
        self._remembered = {}

    def _get(self, key, query):
        """Returns the remembered answer or asks again and remembers it."""
        now = self.clock()
        if key in self._remembered:
            moment, data = self._remembered[key]
            if now - moment < self.seconds:
                return data
        # If query() raises an error, we remember nothing. That way we ask
        # again next time, instead of keeping the error.
        data = query()
        self._remembered[key] = (now, data)
        return data

    def get_clients(self):
        """Returns all clients, at most a few seconds old."""
        return self._get("clients", self.inner.get_clients)

    def get_history(self, client_id):
        """Returns the history of a client, at most a few seconds old."""
        # lambda: a small function without a name. It only calls get_history
        # when _get needs it, and not already here.
        return self._get(("history", client_id),
                         lambda: self.inner.get_history(client_id))
