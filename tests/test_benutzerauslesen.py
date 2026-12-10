"""Tests fuer die plattformunabhaengigen Benutzerpfade und das Logging."""

from types import SimpleNamespace

import client.BenutzerAuslesen as BenutzerAuslesen


def test_windows_standardpfad(monkeypatch, tmp_path):
    monkeypatch.setattr(BenutzerAuslesen.platform, "system", lambda: "Windows")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    erwarteter_ordner = tmp_path / "MoWaTo" / "Logs"
    assert BenutzerAuslesen.standard_logordner() == erwarteter_ordner


def test_linux_standardpfad(monkeypatch, tmp_path):
    monkeypatch.setattr(BenutzerAuslesen.platform, "system", lambda: "Linux")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))

    erwarteter_ordner = tmp_path / "MoWaTo" / "logs"
    assert BenutzerAuslesen.standard_logordner() == erwarteter_ordner


def test_eigener_logpfad_liefert_pid_datei(monkeypatch, tmp_path):
    logdatei = tmp_path / "eigene" / "benutzer.log"

    ermittelte_logdatei, pid_datei = BenutzerAuslesen.ermittle_pfade(logdatei)

    assert ermittelte_logdatei == logdatei
    assert pid_datei == tmp_path / "eigene" / "benutzer-monitor.pid"


def test_eingeloggte_nutzer_werden_ins_log_geschrieben(tmp_path, monkeypatch):
    logdatei = tmp_path / "benutzer.log"
    logger = BenutzerAuslesen.konfiguriere_logger(logdatei)
    user = SimpleNamespace(name="testuser", terminal="tty1", host="localhost")
    monkeypatch.setattr(BenutzerAuslesen.psutil, "users", lambda: [user])

    BenutzerAuslesen.eingeloggte_nutzer_ermitteln(logger)

    inhalt = logdatei.read_text(encoding="utf-8")
    assert "Benutzer: testuser" in inhalt
    assert "Terminal: tty1" in inhalt
