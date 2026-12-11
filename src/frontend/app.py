"""Modul app: die Web-Anwendung des Frontends (Flask).

Dieses Modul verbindet Datenquelle, Status-Logik und HTML-Vorlagen. Es holt
die Daten nie selbst, sondern fragt immer die Datenquelle. Siehe
docs/Frontend-Plan.md.

Starten (aus dem Hauptverzeichnis des Repositorys):

    python -m src.frontend.app

Danach im Browser http://127.0.0.1:5000 öffnen.
"""

import os
from datetime import datetime

from flask import Flask, render_template

from src.frontend.datenquelle import MockDatenquelle
from src.frontend.status import ist_offline, status_des_clients

# Die Mock-Daten haben feste Zeitpunkte (10.12.2026, neueste um 09:00 Uhr).
# Würde die Seite mit der echten Uhrzeit rechnen, wären alle Clients
# "offline". Darum rechnet sie im Mock-Betrieb mit dieser festen Zeit.
MOCK_JETZT = datetime(2026, 12, 10, 9, 5, 0)

# Text, der angezeigt wird, wenn ein Client noch nie Messwerte geschickt hat.
KEINE_DATEN = "keine Daten"


def mock_uhr():
    """Gibt immer dieselbe Zeit zurück, passend zu den Mock-Daten."""
    return MOCK_JETZT


def datenquelle_aus_umgebung():
    """Wählt die Datenquelle anhand der Umgebungsvariable MOWATO_DATENQUELLE."""
    art = os.environ.get("MOWATO_DATENQUELLE", "mock")
    if art == "mock":
        return MockDatenquelle()
    # "api" kommt erst, wenn es das Backend gibt (Schritt 7 im Frontend-Plan).
    raise ValueError(
        f"Unbekannte Datenquelle '{art}'. Zurzeit gibt es nur 'mock'.")


def uhr_fuer(datenquelle):
    """Gibt die passende Uhr zurück: feste Zeit für Mock-Daten, sonst die echte."""
    if isinstance(datenquelle, MockDatenquelle):
        return mock_uhr
    # Achtung: datetime.now ohne Klammern. Wir geben die Funktion selbst
    # zurück, nicht die Uhrzeit von jetzt. Aufgerufen wird sie erst später.
    return datetime.now


def formatiere_zeitpunkt(messung):
    """Gibt den Zeitpunkt einer Messung lesbar zurück, ohne Messung 'keine Daten'."""
    if messung is None:
        return KEINE_DATEN
    zeitpunkt = datetime.fromisoformat(messung["zeitpunkt"])
    return zeitpunkt.strftime("%d.%m.%Y %H:%M")


def baue_uebersicht(clients, jetzt):
    """Bereitet die Clients als Zeilen für die Übersichtstabelle auf."""
    # Hier wird gerechnet, in der HTML-Vorlage nur noch angezeigt. So lässt
    # sich diese Funktion ohne Browser und ohne Flask testen.
    zeilen = []
    for client in clients:
        letzte_messung = client["letzte_messung"]
        status = status_des_clients(letzte_messung)
        if status is None:
            status = KEINE_DATEN
        if ist_offline(letzte_messung, jetzt):
            verbindung = "offline"
        else:
            verbindung = "online"
        zeilen.append({
            "rechnername": client["rechnername"],
            "betriebssystem": client["betriebssystem"],
            "letzte_meldung": formatiere_zeitpunkt(letzte_messung),
            "status": status,
            "verbindung": verbindung,
        })
    return zeilen


def erstelle_app(datenquelle=None, uhr=None):
    """Baut die Flask-Anwendung mit Datenquelle und Uhr und gibt sie zurück."""
    # Datenquelle und Uhr kommen von außen, wie mail_sender in alarm.py.
    # Tests geben eigene Mock-Daten und eine feste Uhr hinein.
    if datenquelle is None:
        datenquelle = datenquelle_aus_umgebung()
    if uhr is None:
        uhr = uhr_fuer(datenquelle)

    app = Flask(__name__)

    # @app.route("/") verbindet die Adresse "/" (Startseite) mit der Funktion
    # darunter. Ruft jemand die Seite auf, führt Flask sie aus und schickt
    # das Ergebnis als HTML an den Browser.
    @app.route("/")
    def uebersicht():
        """Zeigt alle Clients mit Status als Tabelle."""
        jetzt = uhr()
        zeilen = baue_uebersicht(datenquelle.hole_clients(), jetzt)
        return render_template(
            "uebersicht.html",
            zeilen=zeilen,
            stand=jetzt.strftime("%d.%m.%Y %H:%M"),
        )

    return app


if __name__ == "__main__":
    erstelle_app().run()
