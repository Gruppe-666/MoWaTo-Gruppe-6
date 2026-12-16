from datetime import datetime

import pytest

from src.backend.db import cleanup
from src.backend.db.cleanup import clean_up, main
from src.backend.db.database import DatabaseUnavailable

NOW = datetime(2026, 12, 15, 3, 0, 0)


def fixed_clock():
    """Stand-in for the clock: always returns NOW."""
    return NOW


class FakeStorage:
    """Remembers what delete_old_measurements was called with."""

    def __init__(self, connection_url="", deleted=3):
        self.connection_url = connection_url
        self.deleted = deleted
        self.calls = []

    def delete_old_measurements(self, days, now):
        self.calls.append((days, now))
        return self.deleted


def test_clean_up_passes_days_and_time_on():
    storage = FakeStorage()

    message = clean_up(storage, 30, NOW)

    assert storage.calls == [(30, NOW)]
    assert message == "Deleted 3 measurements older than 30 days."


def test_main_uses_the_settings_from_the_environment(monkeypatch, capsys):
    created = []

    def build_storage(url):
        storage = FakeStorage(url, deleted=0)
        created.append(storage)
        return storage

    # main builds the PostgresStorage itself. We replace it for the test.
    monkeypatch.setattr(cleanup, "PostgresStorage", build_storage)

    main({"MOWATO_DATABASE_URL": "postgresql://test.local/x",
          "MOWATO_RETENTION_DAYS": "90"}, clock=fixed_clock)

    assert created[0].connection_url == "postgresql://test.local/x"
    assert created[0].calls == [(90, NOW)]
    assert "Deleted 0 measurements" in capsys.readouterr().out


def test_main_without_database_url_ends_with_error():
    with pytest.raises(SystemExit, match="MOWATO_DATABASE_URL is missing"):
        main({}, clock=fixed_clock)


def test_main_without_database_ends_with_error(monkeypatch):
    class Unreachable:
        def __init__(self, url):
            pass

        def delete_old_measurements(self, days, now):
            raise DatabaseUnavailable("Connection refused")

    monkeypatch.setattr(cleanup, "PostgresStorage", Unreachable)

    with pytest.raises(SystemExit, match="Connection refused"):
        main({"MOWATO_DATABASE_URL": "postgresql://test.local/x"},
             clock=fixed_clock)
