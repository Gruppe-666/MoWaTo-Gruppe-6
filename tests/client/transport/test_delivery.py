"""Tests for src/client/delivery.py.

Instead of a real backend, most tests use a fake sender: a function that
remembers the messages or raises an error. tests/test_integration.py checks
the real way over HTTP.
"""

import io
import json
import urllib.error

import pytest

from src.client.transport import delivery, storage

URL = "http://backend.test.local:5001"
KEY = "client-key-0123456789"


class FakeSender:
    """Fake for send_measurement: remembers everything or raises an error."""

    def __init__(self, error=None):
        self.sent = []
        self.error = error

    def __call__(self, message, backend_url, key):
        if self.error is not None:
            raise self.error
        self.sent.append(message)


def test_sent_successfully(tmp_path):
    sender = FakeSender()

    result = delivery.deliver_measurement({"no": 1}, URL, KEY, tmp_path, sender)

    assert result == delivery.SENT
    assert sender.sent == [{"no": 1}]
    assert storage.buffered_files(tmp_path) == []


def test_backend_unreachable_buffers(tmp_path):
    sender = FakeSender(error=OSError("Connection refused"))

    result = delivery.deliver_measurement({"no": 1}, URL, KEY, tmp_path, sender)

    assert result == delivery.BUFFERED
    assert len(storage.buffered_files(tmp_path)) == 1


def test_rejected_measurement_is_not_buffered(tmp_path):
    sender = FakeSender(error=delivery.MeasurementRejected("HTTP 400"))

    result = delivery.deliver_measurement({"no": 1}, URL, KEY, tmp_path, sender)

    assert result == delivery.REJECTED
    assert storage.buffered_files(tmp_path) == []


def test_buffer_is_sent_first_and_in_order(tmp_path):
    storage.buffer_measurement({"no": 1}, tmp_path)
    storage.buffer_measurement({"no": 2}, tmp_path)
    sender = FakeSender()

    result = delivery.deliver_measurement({"no": 3}, URL, KEY, tmp_path, sender)

    assert result == delivery.SENT
    assert sender.sent == [{"no": 1}, {"no": 2}, {"no": 3}]
    assert storage.buffered_files(tmp_path) == []


def test_broken_file_in_the_buffer_is_discarded(tmp_path):
    (tmp_path / "measurement-00000000-broken.json").write_text("{", encoding="utf-8")
    sender = FakeSender()

    delivery.deliver_measurement({"no": 1}, URL, KEY, tmp_path, sender)

    assert sender.sent == [{"no": 1}]
    assert storage.buffered_files(tmp_path) == []


class FakeResponse:
    """Fake for the response of urlopen (used with "with")."""

    status = 201

    def __enter__(self):
        return self

    def __exit__(self, *error_info):
        return False


def test_send_transmits_json_and_key(monkeypatch):
    requests = []

    def fake_urlopen(request, timeout):
        requests.append(request)
        return FakeResponse()

    monkeypatch.setattr(delivery.urllib.request, "urlopen", fake_urlopen)

    assert delivery.send_measurement({"no": 1}, URL + "/", KEY) == 201

    request = requests[0]
    assert request.full_url == URL + "/measurements"
    assert request.get_method() == "POST"
    assert request.get_header("Authorization") == f"Bearer {KEY}"
    assert json.loads(request.data) == {"no": 1}


def test_without_key_nothing_is_sent():
    with pytest.raises(OSError, match="client_key"):
        delivery.send_measurement({"no": 1}, URL, None)


def http_error(code):
    """Builds an HTTPError, as urlopen raises it for an error response."""
    body = io.BytesIO(b'{"errors": ["Example"]}')
    return urllib.error.HTTPError(URL, code, "Error", {}, body)


@pytest.mark.parametrize("code, expected_error", [
    (400, delivery.MeasurementRejected),   # measurement invalid: discard
    (401, OSError),                        # wrong key: buffer
    (503, OSError),                        # database gone: buffer
])
def test_http_errors_are_classified_correctly(monkeypatch, code, expected_error):
    def fake_urlopen(request, timeout):
        raise http_error(code)

    monkeypatch.setattr(delivery.urllib.request, "urlopen", fake_urlopen)

    with pytest.raises(expected_error, match=str(code)):
        delivery.send_measurement({"no": 1}, URL, KEY)
