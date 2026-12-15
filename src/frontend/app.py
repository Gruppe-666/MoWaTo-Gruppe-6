"""Modul app: die Web-Anwendung des Frontends (Flask).

Dieses Modul verbindet Datenquelle, Aufbereitung (anzeige.py) und
HTML-Vorlagen. Es holt die Daten nie selbst, sondern fragt immer die
Datenquelle. Gerechnet und formatiert wird in anzeige.py, die Vorlagen zeigen
die fertigen Texte nur an. Siehe docs/Frontend-Plan.md.

Starten (aus dem Hauptverzeichnis des Repositorys):

    python -m src.frontend.app

Danach im Browser http://127.0.0.1:5000 öffnen. Ohne weitere Einstellungen
zeigt das Frontend Mock-Daten. Echte Daten: MOWATO_DATENQUELLE=api,
siehe docs/Frontend-Plan.md#konfiguration.
"""

import logging
import os
from datetime import datetime

import waitress
from flask import Flask, abort, jsonify, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

from src.frontend.anzeige import (
    ABFRAGE_SEKUNDEN,
    ANZEIGE,
    DARSTELLUNG,
    aktuelle_probleme,
    alarm_meldungen,
    baue_detail,
    baue_kacheln,
    baue_testalarm,
    baue_uebersicht,
    finde_client,
    zusammenfassung,
)
from src.frontend.datenquelle import (
    AnmeldungFehler,
    ApiDatenquelle,
    BackendFehler,
    MockDatenquelle,
    ZwischenspeicherDatenquelle,
)
from src.frontend.konfiguration import MOCK, lade_konfiguration
from src.frontend.status import OFFLINE_NACH

# Ein eigener Logger für das Frontend. Im Cluster landen die Meldungen im
# Log des Pods (kubectl logs).
logger = logging.getLogger("mowato.frontend")

# Die Mock-Daten haben feste Zeitpunkte (10.12.2026, neueste um 09:00 Uhr).
# Würde die Seite mit der echten Uhrzeit rechnen, wären alle Clients
# "offline". Darum rechnet sie im Mock-Betrieb mit dieser festen Zeit.
MOCK_JETZT = datetime(2026, 12, 10, 9, 5, 0)

# Sicherheits-Header, die bei jeder Antwort mitgeschickt werden. Sie sagen
# dem Browser, was er auf unserer Seite nicht tun soll.
SICHERHEITS_HEADER = {
    # Content-Security-Policy (CSP): Skripte nur von unserer eigenen Adresse.
    # Selbst wenn jemand es schafft, <script> in einen Rechnernamen zu
    # schmuggeln und Jinja2 das übersieht, führt der Browser es nicht aus.
    # 'unsafe-inline' bei style-src erlaubt style="width: 72%" an den Balken.
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"),
    # Den Inhaltstyp nicht raten, sondern dem Server glauben.
    "X-Content-Type-Options": "nosniff",
    # Anderen Seiten beim Klick auf einen Link nicht verraten, woher man kommt.
    "Referrer-Policy": "same-origin",
}


def mock_uhr():
    """Gibt immer dieselbe Zeit zurück, passend zu den Mock-Daten."""
    return MOCK_JETZT


def baue_datenquelle(konfiguration):
    """Baut die Datenquelle, die zur Konfiguration passt."""
    if konfiguration.datenquelle == MOCK:
        quelle = MockDatenquelle()
    else:
        quelle = ApiDatenquelle(konfiguration.backend_url,
                                konfiguration.lese_schluessel)
    if konfiguration.zwischenspeicher_sekunden > 0:
        # Um die eigentliche Datenquelle herum: siehe
        # ZwischenspeicherDatenquelle in datenquelle.py.
        quelle = ZwischenspeicherDatenquelle(
            quelle, konfiguration.zwischenspeicher_sekunden)
    return quelle


def uhr_fuer(konfiguration):
    """Gibt die passende Uhr zurück: feste Zeit für Mock-Daten, sonst die echte."""
    if konfiguration.datenquelle == MOCK:
        return mock_uhr
    # Achtung: datetime.now ohne Klammern. Wir geben die Funktion selbst
    # zurück, nicht die Uhrzeit von jetzt. Aufgerufen wird sie erst später.
    return datetime.now


def setze_sicherheits_header(antwort):
    """Hängt die Sicherheits-Header an eine Antwort und gibt sie zurück."""
    for name, wert in SICHERHEITS_HEADER.items():
        # setdefault: Hat eine Antwort den Header schon, bleibt ihr Wert.
        antwort.headers.setdefault(name, wert)
    return antwort


def registriere_fehlerseiten(app):
    """Sorgt dafür, dass Fehler als verständliche Seite angezeigt werden."""

    def fehlerseite(titel, text, statuscode):
        """Zeigt die Fehlerseite an, bei /alarme.json stattdessen JSON."""
        # alarm.js erwartet JSON. Eine HTML-Seite könnte es nicht lesen.
        if request.path == "/alarme.json":
            return jsonify({"fehler": [text]}), statuscode
        return render_template("fehler.html", titel=titel, text=text,
                               statuscode=statuscode), statuscode

    # Die Reihenfolge der Prüfung macht Flask selbst: Es nimmt den Handler
    # der genauesten Klasse. AnmeldungFehler ist genauer als BackendFehler.
    @app.errorhandler(AnmeldungFehler)
    def anmeldung_fehler(fehler):
        """Das Backend lehnt den Schlüssel ab: ein Fehler in der Einrichtung."""
        logger.error("Anmeldung beim Backend abgelehnt: %s", fehler)
        # 502 "Bad Gateway": Das Frontend arbeitet richtig, aber der Dienst
        # dahinter hat uns abgewiesen. Den Schlüssel zeigen wir nie an.
        return fehlerseite(
            "Anmeldung beim Backend fehlgeschlagen",
            "Das Backend lehnt den Lese-Schlüssel des Frontends ab. "
            "Bitte die Einrichtung prüfen (MOWATO_LESE_SCHLUESSEL).", 502)

    @app.errorhandler(BackendFehler)
    def backend_fehler(fehler):
        """Zeigt einen Hinweis, wenn das Backend nicht antwortet."""
        logger.error("Backend-Fehler: %s", fehler)
        # 503 heißt "Dienst gerade nicht verfügbar". alarm.js prüft
        # antwort.ok und versucht es beim nächsten Mal wieder.
        return fehlerseite(
            "Backend nicht erreichbar",
            "Das Backend ist gerade nicht erreichbar. "
            "Bitte später neu laden.", 503)

    @app.errorhandler(404)
    def nicht_gefunden(fehler):
        """Zeigt eine eigene Seite für unbekannte Adressen und Clients."""
        return fehlerseite("Nicht gefunden",
                           "Diese Seite oder diesen Client gibt es nicht.", 404)


def erstelle_app(datenquelle, uhr=datetime.now, mit_testalarm=None):
    """Baut die Flask-Anwendung mit Datenquelle und Uhr und gibt sie zurück."""
    # Datenquelle und Uhr kommen von außen, wie mail_sender in alarm.py.
    # Tests geben eigene Mock-Daten und eine feste Uhr hinein.
    if mit_testalarm is None:
        # Testalarm nur mit Mock-Daten: Die sind ohnehin erfunden. Mit
        # echten Daten soll niemand Fake-Alarme auslösen können, die man
        # für echt halten könnte.
        mit_testalarm = isinstance(datenquelle, MockDatenquelle)
    # Hier merkt sich die App die ausgelösten Testalarme, solange sie läuft.
    # Nach einem Neustart ist die Liste wieder leer.
    testalarme = []

    app = Flask(__name__)
    app.after_request(setze_sicherheits_header)
    registriere_fehlerseiten(app)

    # Werte, die jede Vorlage braucht (Kopfzeile in basis.html). So muss
    # nicht jede Seite sie einzeln übergeben.
    @app.context_processor
    def gemeinsame_werte():
        """Gibt die Werte zurück, die in jeder Vorlage verfügbar sind."""
        return {
            "stand": uhr().strftime("%d.%m.%Y %H:%M"),
            "abfrage_sekunden": ABFRAGE_SEKUNDEN,
            "mit_testalarm": mit_testalarm,
            "darstellung": DARSTELLUNG,
        }

    # @app.route("/") verbindet die Adresse "/" (Startseite) mit der Funktion
    # darunter. Ruft jemand die Seite auf, führt Flask sie aus und schickt
    # das Ergebnis als HTML an den Browser.
    @app.route("/")
    def uebersicht():
        """Zeigt Zusammenfassung, aktuelle Probleme und alle Clients."""
        jetzt = uhr()
        clients = datenquelle.hole_clients()
        zeilen = baue_uebersicht(clients, jetzt)
        spalten = [anzeige["name"] for anzeige in ANZEIGE.values()]
        return render_template(
            "uebersicht.html",
            kacheln=baue_kacheln(zusammenfassung(zeilen)),
            probleme=aktuelle_probleme(clients, jetzt),
            spalten=spalten,
            zeilen=zeilen,
            offline_minuten=int(OFFLINE_NACH.total_seconds() // 60),
        )

    # <path:client_id>: Der Teil der Adresse nach /clients/ wird als
    # client_id übergeben, auch wenn er ein "/" enthält.
    @app.route("/clients/<path:client_id>")
    def client_detail(client_id):
        """Zeigt den Verlauf der Messwerte eines Clients."""
        jetzt = uhr()
        client = finde_client(datenquelle.hole_clients(), client_id)
        if client is None:
            abort(404)
        try:
            verlauf = datenquelle.hole_verlauf(client_id)
        except KeyError:
            abort(404)
        # request.args sind die Werte nach "?" in der Adresse,
        # z. B. /clients/pc-1?zeitraum=7d.
        detail = baue_detail(client, verlauf, jetzt,
                             request.args.get("zeitraum", ""))
        spalten = [anzeige["name"] for anzeige in ANZEIGE.values()]
        return render_template("client.html", detail=detail,
                               spalten=spalten)

    # Diese Adresse liefert keine Seite, sondern Daten im JSON-Format. Sie ist
    # für static/alarm.js gedacht, das sie regelmäßig im Hintergrund abfragt.
    @app.route("/alarme.json")
    def alarme():
        """Gibt die Probleme, die einen Alarmton auslösen, als JSON zurück."""
        jetzt = uhr()
        probleme = aktuelle_probleme(datenquelle.hole_clients(), jetzt)
        # Testalarme hinten anhängen. Für alarm.js sehen sie aus wie echte.
        return jsonify({"alarme": alarm_meldungen(probleme) + testalarme})

    # methods=["POST"]: Diese Adresse ändert etwas auf dem Server. Dafür
    # nimmt man POST, nicht GET. GET-Adressen ruft der Browser manchmal von
    # selbst auf (z. B. beim Vorausladen), und das soll keinen Alarm auslösen.
    @app.route("/demo/testalarm", methods=["POST"])
    def testalarm():
        """Legt einen erfundenen Alarm an, der bei /alarme.json mitkommt."""
        if not mit_testalarm:
            abort(404)  # mit echten Daten gibt es diese Adresse nicht
        neuer_alarm = baue_testalarm(len(testalarme) + 1)
        testalarme.append(neuer_alarm)
        # 201 heißt "angelegt": Der Server hat etwas Neues erzeugt.
        return jsonify({"testalarm": neuer_alarm}), 201

    @app.route("/status")
    def status():
        """Meldet, dass das Frontend läuft (für K3s, ohne Backend)."""
        # K3s fragt diese Adresse regelmäßig ab (Probes in deploy/k3s/).
        # Bewusst ohne das Backend zu fragen: Ist nur das Backend weg, soll
        # das Frontend erreichbar bleiben und den Hinweis "Backend nicht
        # erreichbar" zeigen. Ein Neustart des Frontends würde nichts helfen.
        return jsonify({"status": "OK", "meldung": "Frontend läuft"}), 200

    return app


def main():
    """Liest die Konfiguration und startet das Frontend mit waitress."""
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    try:
        konfiguration = lade_konfiguration(os.environ)
    except ValueError as fehler:
        # Wie im Backend: kurze Meldung, Exit-Code 1. K3s zeigt sie im Log
        # und startet den Pod neu.
        raise SystemExit(f"Frontend startet nicht: {fehler}") from fehler

    app = erstelle_app(baue_datenquelle(konfiguration),
                       uhr_fuer(konfiguration),
                       mit_testalarm=konfiguration.datenquelle == MOCK)
    if konfiguration.hinter_proxy:
        # Im Cluster steht Traefik vor dem Frontend. Für Flask sieht es dann
        # so aus, als käme jede Anfrage von Traefik. ProxyFix liest die
        # X-Forwarded-...-Header, die Traefik setzt, und stellt die echte
        # Adresse des Browsers wieder her. Nur einschalten, wenn wirklich ein
        # Proxy davor steht: Sonst könnte jeder diese Header fälschen.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    logger.info("Frontend startet auf %s:%s mit Datenquelle '%s'",
                konfiguration.host, konfiguration.port,
                konfiguration.datenquelle)
    # waitress statt app.run(): app.run() startet den Entwicklungsserver von
    # Flask, der laut Flask-Doku nicht für den Betrieb gedacht ist. Wie im
    # Backend.
    waitress.serve(app, host=konfiguration.host, port=konfiguration.port)


if __name__ == "__main__":
    main()
