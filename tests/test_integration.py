"""Integrationstests: monitoring und alarm laufen zusammen.

Anders als die Unit-Tests rufen diese Tests das Programm über monitoring.main()
auf, so als würde jemand das Skript in der Konsole starten. Ersetzt werden nur
die Ränder des Systems: psutil (Messwert) und smtplib.SMTP (Mailserver).
"""

import smtplib
from types import SimpleNamespace

from src.client import monitoring


class FalscherSmtpServer:
    """Attrappe für smtplib.SMTP: verschickt nichts, merkt sich aber alles."""

    gesendete_nachrichten = []
    starttls_aufgerufen = False

    def __init__(self, server, port):
        self.server = server
        self.port = port

    def __enter__(self):
        return self

    def __exit__(self, *fehler_info):
        return False

    def starttls(self):
        FalscherSmtpServer.starttls_aufgerufen = True

    def login(self, benutzer, passwort):
        pass

    def send_message(self, nachricht):
        FalscherSmtpServer.gesendete_nachrichten.append(nachricht)


def bereite_vor(monkeypatch, belegung_in_prozent):
    """Setzt einen festen Messwert und den falschen Mailserver ein."""
    speicher = SimpleNamespace(total=1024**3, used=0, free=0,
                               percent=belegung_in_prozent)
    monkeypatch.setattr(monitoring.sammler.psutil, "disk_usage",
                        lambda pfad: speicher)

    FalscherSmtpServer.gesendete_nachrichten = []
    FalscherSmtpServer.starttls_aufgerufen = False
    monkeypatch.setattr(smtplib, "SMTP", FalscherSmtpServer)


def starte_monitoring(logdatei, softlimit, hardlimit, *weitere_parameter):
    """Ruft das Programm wie auf der Kommandozeile auf (nur Plattenplatz)."""
    monitoring.main([
        "--check", "disk",
        "--disk-soft", str(softlimit),
        "--disk-hard", str(hardlimit),
        "--logdatei", str(logdatei),
        "--mail-empfaenger", "admin@test.local",
        *weitere_parameter,
    ])


def test_niedriges_hardlimit_erzeugt_logeintrag_und_mail(monkeypatch, tmp_path):
    bereite_vor(monkeypatch, belegung_in_prozent=50)
    logdatei = tmp_path / "alarm.log"

    starte_monitoring(logdatei, 1, 2)

    assert "ALARM (Hardlimit)" in logdatei.read_text(encoding="utf-8")
    assert len(FalscherSmtpServer.gesendete_nachrichten) == 1
    mail = FalscherSmtpServer.gesendete_nachrichten[0]
    assert mail["To"] == "admin@test.local"
    assert "Hardlimit" in mail["Subject"]
    assert "50" in mail.get_content()
    assert FalscherSmtpServer.starttls_aufgerufen


def test_nur_softlimit_erzeugt_logeintrag_aber_keine_mail(monkeypatch, tmp_path):
    bereite_vor(monkeypatch, belegung_in_prozent=50)
    logdatei = tmp_path / "alarm.log"

    starte_monitoring(logdatei, 1, 99)

    assert "WARNUNG (Softlimit)" in logdatei.read_text(encoding="utf-8")
    assert FalscherSmtpServer.gesendete_nachrichten == []


def test_unter_den_limits_entsteht_weder_log_noch_mail(monkeypatch, tmp_path):
    bereite_vor(monkeypatch, belegung_in_prozent=50)
    logdatei = tmp_path / "alarm.log"

    starte_monitoring(logdatei, 80, 90)

    assert not logdatei.exists()
    assert FalscherSmtpServer.gesendete_nachrichten == []


def test_nicht_erreichbarer_mailserver_wird_geloggt(monkeypatch, tmp_path):
    bereite_vor(monkeypatch, belegung_in_prozent=50)

    def server_nicht_erreichbar(server, port):
        raise ConnectionRefusedError("Server nicht erreichbar")

    monkeypatch.setattr(smtplib, "SMTP", server_nicht_erreichbar)
    logdatei = tmp_path / "alarm.log"

    starte_monitoring(logdatei, 1, 2)

    inhalt = logdatei.read_text(encoding="utf-8")
    assert "ALARM (Hardlimit)" in inhalt
    assert "E-Mail konnte nicht gesendet werden" in inhalt


def test_kein_tls_ruft_starttls_nicht_auf(monkeypatch, tmp_path):
    bereite_vor(monkeypatch, belegung_in_prozent=50)
    logdatei = tmp_path / "alarm.log"

    starte_monitoring(logdatei, 1, 2, "--kein-tls")

    assert len(FalscherSmtpServer.gesendete_nachrichten) == 1
    assert not FalscherSmtpServer.starttls_aufgerufen
