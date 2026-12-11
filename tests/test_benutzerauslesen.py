"""Tests fuer die plattformunabhaengigen Benutzerpfade und das Logging."""

from types import SimpleNamespace

from src.client import BenutzerAuslesen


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


def test_pid_lesen_liefert_none_bei_fehlender_oder_kaputter_datei(tmp_path):
    pid_datei = tmp_path / "benutzer-monitor.pid"
    assert BenutzerAuslesen.pid_lesen(pid_datei) is None

    pid_datei.write_text("keine-zahl", encoding="utf-8")
    assert BenutzerAuslesen.pid_lesen(pid_datei) is None

    pid_datei.write_text("1234\n", encoding="utf-8")
    assert BenutzerAuslesen.pid_lesen(pid_datei) == 1234


def test_stoppen_beendet_prozess_und_loescht_pid_datei(monkeypatch, tmp_path):
    logdatei = tmp_path / "benutzer.log"
    pid_datei = tmp_path / "benutzer-monitor.pid"
    pid_datei.write_text("4321", encoding="utf-8")
    beendet = []

    class FalscherProzess:
        def __init__(self, pid):
            self.pid = pid

        def terminate(self):
            beendet.append(self.pid)

    monkeypatch.setattr(BenutzerAuslesen.psutil, "Process", FalscherProzess)

    BenutzerAuslesen.ueberwachung_stoppen(logdatei)

    assert beendet == [4321]
    assert not pid_datei.exists()
    assert "Benutzerüberwachung wurde beendet." in logdatei.read_text(
        encoding="utf-8")


def test_stoppen_ohne_pid_datei_meldet_keine_ueberwachung(tmp_path, capsys):
    BenutzerAuslesen.ueberwachung_stoppen(tmp_path / "benutzer.log")

    assert "läuft nicht" in capsys.readouterr().out
