"""Tests for src/client/storage.py."""

import json

from src.client.transport import storage


def test_json_is_written_without_temporary_files(tmp_path):
    file = tmp_path / "new" / "last_measurement.json"

    storage.write_json_atomically({"value": "ä"}, file)
    storage.write_json_atomically({"value": 2}, file)

    assert json.loads(file.read_text(encoding="utf-8")) == {"value": 2}
    assert [f.name for f in file.parent.iterdir()] == ["last_measurement.json"]


def test_buffer_returns_the_oldest_measurement_first(tmp_path):
    for number in range(3):
        storage.buffer_measurement({"number": number}, tmp_path)

    files = storage.buffered_files(tmp_path)

    contents = [json.loads(f.read_text(encoding="utf-8"))["number"] for f in files]
    assert contents == [0, 1, 2]


def test_empty_or_missing_buffer(tmp_path):
    assert storage.buffered_files(tmp_path / "does-not-exist") == []


def test_full_buffer_deletes_the_oldest(tmp_path):
    for number in range(5):
        storage.buffer_measurement({"number": number}, tmp_path)

    storage.limit_buffer(tmp_path, max_count=2)

    files = storage.buffered_files(tmp_path)
    contents = [json.loads(f.read_text(encoding="utf-8"))["number"] for f in files]
    assert contents == [3, 4]
