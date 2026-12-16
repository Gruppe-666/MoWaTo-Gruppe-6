"""Integration tests: agent and backend really talk to each other over HTTP.

Unlike the unit tests, almost everything is real here:

- The agent really measures the computer (psutil) and starts through
  agent.main(), as if someone typed "python mowato.py run".
- The real backend (src/backend/app.py) runs on a free port and checks every
  measurement with its real rules.

Only the edges are replaced: the database (FakeStorage), the mail server
(FakeSmtpServer) and the temperature. The temperature because sensors differ
from computer to computer and Windows does not measure it (decision 0019).
It has its own tests.
"""

import json
import smtplib
import threading
from wsgiref.simple_server import WSGIRequestHandler, make_server

import pytest

from src.backend.app import create_app
from src.backend.config import Config
from src.client import agent
from src.client.collect import measurement

CLIENT_KEY = "client-key-0123456789"


class FakeStorage:
    """Stand-in for the database of the backend: remembers the measurements."""

    def __init__(self):
        self.measurements = []

    def is_reachable(self):
        return True

    def save_measurement(self, measurement_data):
        self.measurements.append(measurement_data)


class QuietHandler(WSGIRequestHandler):
    """Like WSGIRequestHandler, but does not print every request."""

    def log_message(self, *arguments):
        pass


@pytest.fixture
def backend():
    """Starts the real backend in its own thread on a free port."""
    storage = FakeStorage()
    app = create_app(storage, Config(
        database_url="unused",
        client_key=CLIENT_KEY,
        read_key="read-key-0123456789",
    ))
    # Port 0 means: the operating system picks a free port.
    server = make_server("127.0.0.1", 0, app, handler_class=QuietHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    storage.url = f"http://127.0.0.1:{server.server_port}"
    yield storage

    server.shutdown()
    server.server_close()


@pytest.fixture(autouse=True)
def fixed_temperature(monkeypatch):
    """Replaces only the temperature measurement (see docstring above)."""
    monkeypatch.setattr(measurement, "measure_temperature", lambda: {
        "cpu_celsius": None, "values": [], "hint": "replaced in test"})


# FakeSmtpServer collects all "sent" mails here.
sent_mails = []


class FakeSmtpServer:
    """Stand-in for smtplib.SMTP: sends nothing, but remembers everything."""

    def __init__(self, server, port):
        self.server = server
        self.port = port

    def __enter__(self):
        return self

    def __exit__(self, *error_info):
        return False

    def starttls(self):
        pass

    def send_message(self, message):
        sent_mails.append(message)


def write_config(data_dir, key=CLIENT_KEY, **more):
    """Creates a config.json with the key for the test backend."""
    data_dir.mkdir(parents=True, exist_ok=True)
    settings = {"client_key": key, "client_id": "pc-test"}
    settings.update(more)
    (data_dir / "config.json").write_text(
        json.dumps(settings), encoding="utf-8")


def start_run(data_dir, backend_url):
    """Calls the agent like: python mowato.py run --backend-url ..."""
    return agent.main(["--data-dir", str(data_dir),
                       "run", "--backend-url", backend_url])


def test_real_measurement_arrives_at_the_backend(tmp_path, backend):
    write_config(tmp_path)

    exit_code = start_run(tmp_path, backend.url)

    assert exit_code == 0
    assert len(backend.measurements) == 1
    arrived = backend.measurements[0]
    assert arrived["client_id"] == "pc-test"
    assert 0 <= arrived["cpu_percent"] <= 100
    assert "details" in arrived


def test_without_backend_buffer_and_send_later(tmp_path, backend):
    write_config(tmp_path)
    # Port 9 ("discard") is practically never open: the backend is "gone".
    assert start_run(tmp_path, "http://127.0.0.1:9") == 1
    assert len(list((tmp_path / "buffer").glob("*.json"))) == 1

    # Backend is back: old and new measurement arrive, the oldest first.
    assert start_run(tmp_path, backend.url) == 0
    assert len(backend.measurements) == 2
    first, second = backend.measurements
    assert first["timestamp"] <= second["timestamp"]
    assert list((tmp_path / "buffer").glob("*.json")) == []


def test_wrong_key_buffers_instead_of_discarding(tmp_path, backend):
    write_config(tmp_path, key="wrong-key-000000000000")

    assert start_run(tmp_path, backend.url) == 1

    assert backend.measurements == []
    assert len(list((tmp_path / "buffer").glob("*.json"))) == 1
    log = (tmp_path / "logs" / "agent.log").read_text(encoding="utf-8")
    assert "401" in log


def test_hard_limit_writes_log_and_sends_mail(tmp_path, backend, monkeypatch):
    sent_mails.clear()
    monkeypatch.setattr(smtplib, "SMTP", FakeSmtpServer)
    # At least one process is always running (this test). With hard limit 0
    # it is therefore surely exceeded.
    write_config(
        tmp_path,
        thresholds={"process_count": {"soft_limit": -1, "hard_limit": 0}},
        mail={"server": "localhost", "port": 1025, "tls": True,
              "sender": "agent@test.local", "recipient": "admin@test.local"},
    )

    assert start_run(tmp_path, backend.url) == 0

    log = (tmp_path / "logs" / "alarm.log").read_text(encoding="utf-8")
    assert "ALARM (hard limit): Number of running processes" in log
    assert len(sent_mails) == 1
    mail = sent_mails[0]
    assert mail["To"] == "admin@test.local"
    assert "hard limit" in mail["Subject"]
