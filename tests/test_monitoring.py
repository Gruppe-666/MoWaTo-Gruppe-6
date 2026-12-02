from types import SimpleNamespace

import monitoring


def test_plattenplatz_ermitteln_uses_requested_path(monkeypatch):
    expected = SimpleNamespace(
        total=1024**3, used=512 * 1024**2, free=512 * 1024**2, percent=50
    )
    paths = []

    def fake_disk_usage(path):
        paths.append(path)
        return expected

    monkeypatch.setattr(monitoring.psutil, "disk_usage", fake_disk_usage)

    result = monitoring.plattenplatz_ermitteln("C:\\")

    assert result is expected
    assert paths == ["C:\\"]


def test_plattenplatz_ermitteln_defaults_to_c_drive(monkeypatch, capsys):
    expected = SimpleNamespace(
        total=1024**3, used=512 * 1024**2, free=512 * 1024**2, percent=50
    )
    paths = []
    monkeypatch.setattr(
        monitoring.psutil,
        "disk_usage",
        lambda path: paths.append(path) or expected,
    )

    result = monitoring.plattenplatz_ermitteln()

    assert result is expected
    assert paths == ["C:/"]
    assert capsys.readouterr().out == (
        "Gesamtspeicher: 1.00 GiB\n"
        "Belegter Speicher: 0.50 GiB\n"
        "Freier Speicher: 0.50 GiB\n"
        "Auslastung: 50%\n"
    )
