"""Integrationstests: Agent und Backend sprechen wirklich über HTTP miteinander.

Anders als die Unit-Tests läuft hier fast alles echt:

- Der Agent misst den Rechner wirklich (psutil) und startet über agent.main(),
  so als würde jemand "python mowato.py lauf" eingeben.
- Das echte Backend (src/backend/app.py) läuft auf einem freien Port und
  prüft jede Messung mit seinen echten Regeln.

Ersetzt werden nur die Ränder: die Datenbank (FalscherSpeicher), der
Mailserver (FalscherSmtpServer) und die Temperatur. Die Temperatur, weil
LibreHardwareMonitor unter Windows ohne Adminrechte langsam und unzuverlässig
ist. Sie hat eigene Tests.
"""

import json
import smtplib
import threading
from wsgiref.simple_server import WSGIRequestHandler, make_server

import pytest

from src.backend.app import erstelle_app
from src.backend.konfiguration import Konfiguration
from src.client import agent, messung

CLIENT_SCHLUESSEL = "client-schluessel-0123456789"


class FalscherSpeicher:
    """Attrappe für die Datenbank des Backends: merkt sich die Messungen."""

    def __init__(self):
        self.messungen = []

    def ist_erreichbar(self):
        return True

    def speichere_messung(self, messung_daten):
        self.messungen.append(messung_daten)


class LeiserHandler(WSGIRequestHandler):
    """Wie WSGIRequestHandler, schreibt aber nicht jede Anfrage ins Terminal."""

    def log_message(self, *argumente):
        pass


@pytest.fixture
def backend():
    """Startet das echte Backend in einem eigenen Thread auf einem freien Port."""
    speicher = FalscherSpeicher()
    app = erstelle_app(speicher, Konfiguration(
        datenbank_url="unbenutzt",
        client_schluessel=CLIENT_SCHLUESSEL,
        lese_schluessel="lese-schluessel-0123456789",
    ))
    # Port 0 heißt: Das Betriebssystem sucht einen freien Port aus.
    server = make_server("127.0.0.1", 0, app, handler_class=LeiserHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    speicher.url = f"http://127.0.0.1:{server.server_port}"
    yield speicher

    server.shutdown()
    server.server_close()


@pytest.fixture(autouse=True)
def feste_temperatur(monkeypatch):
    """Ersetzt nur die Temperaturmessung (siehe Docstring oben)."""
    monkeypatch.setattr(messung, "temperatur_ermitteln", lambda: {
        "cpu_grad": None, "werte": [], "hinweis": "im Test ersetzt"})


# Hier sammelt FalscherSmtpServer alle "verschickten" Mails.
gesendete_mails = []


class FalscherSmtpServer:
    """Attrappe für smtplib.SMTP: verschickt nichts, merkt sich aber alles."""

    def __init__(self, server, port):
        self.server = server
        self.port = port

    def __enter__(self):
        return self

    def __exit__(self, *fehler_info):
        return False

    def starttls(self):
        pass

    def send_message(self, nachricht):
        gesendete_mails.append(nachricht)


def konfiguration_schreiben(datenordner, schluessel=CLIENT_SCHLUESSEL, **weitere):
    """Legt eine config.json mit dem Schlüssel für das Test-Backend an."""
    datenordner.mkdir(parents=True, exist_ok=True)
    einstellungen = {"client_schluessel": schluessel, "client_id": "pc-test"}
    einstellungen.update(weitere)
    (datenordner / "config.json").write_text(
        json.dumps(einstellungen), encoding="utf-8")


def starte_lauf(datenordner, backend_url):
    """Ruft den Agenten auf wie: python mowato.py lauf --backend-url ..."""
    return agent.main(["--datenordner", str(datenordner),
                       "lauf", "--backend-url", backend_url])


def test_echte_messung_kommt_im_backend_an(tmp_path, backend):
    konfiguration_schreiben(tmp_path)

    exit_code = starte_lauf(tmp_path, backend.url)

    assert exit_code == 0
    assert len(backend.messungen) == 1
    angekommen = backend.messungen[0]
    assert angekommen["client_id"] == "pc-test"
    assert 0 <= angekommen["cpu_prozent"] <= 100
    assert "details" in angekommen


def test_ohne_backend_puffern_und_spaeter_nachsenden(tmp_path, backend):
    konfiguration_schreiben(tmp_path)
    # Port 9 ("discard") ist praktisch nie offen: Das Backend ist "weg".
    assert starte_lauf(tmp_path, "http://127.0.0.1:9") == 1
    assert len(list((tmp_path / "puffer").glob("*.json"))) == 1

    # Backend wieder da: alte und neue Messung kommen an, älteste zuerst.
    assert starte_lauf(tmp_path, backend.url) == 0
    assert len(backend.messungen) == 2
    erste, zweite = backend.messungen
    assert erste["zeitpunkt"] <= zweite["zeitpunkt"]
    assert list((tmp_path / "puffer").glob("*.json")) == []


def test_falscher_schluessel_puffert_statt_zu_verwerfen(tmp_path, backend):
    konfiguration_schreiben(tmp_path, schluessel="falscher-schluessel-000000")

    assert starte_lauf(tmp_path, backend.url) == 1

    assert backend.messungen == []
    assert len(list((tmp_path / "puffer").glob("*.json"))) == 1
    log = (tmp_path / "logs" / "agent.log").read_text(encoding="utf-8")
    assert "401" in log


def test_hardlimit_schreibt_log_und_sendet_mail(tmp_path, backend, monkeypatch):
    gesendete_mails.clear()
    monkeypatch.setattr(smtplib, "SMTP", FalscherSmtpServer)
    # Mindestens ein Prozess läuft immer (dieser Test). Mit Hardlimit 0
    # wird es also sicher überschritten.
    konfiguration_schreiben(
        tmp_path,
        grenzwerte={"prozessanzahl": {"softlimit": -1, "hardlimit": 0}},
        mail={"server": "localhost", "port": 1025, "tls": True,
              "absender": "agent@test.local", "empfaenger": "admin@test.local"},
    )

    assert starte_lauf(tmp_path, backend.url) == 0

    log = (tmp_path / "logs" / "alarm.log").read_text(encoding="utf-8")
    assert "ALARM (Hardlimit): Anzahl laufender Prozesse" in log
    assert len(gesendete_mails) == 1
    mail = gesendete_mails[0]
    assert mail["To"] == "admin@test.local"
    assert "Hardlimit" in mail["Subject"]
