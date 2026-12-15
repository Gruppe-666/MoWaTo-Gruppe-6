"""Modul app: das Backend (Flask). Nimmt Messwerte an und gibt sie heraus.

Die Clients schicken ihre Messungen per POST an /messwerte. Das Backend prüft
sie (pruefung.py) und speichert sie über einen Speicher (datenbank.py). Das
Frontend fragt die Daten über GET /clients und GET /clients/<id>/messungen
ab. Beide melden sich mit einem Schlüssel an (anmeldung.py). Die Antworten
haben dasselbe Format wie src/frontend/mockdaten.json.
Beschreibung aller Endpunkte und Einstellungen: docs/API.md.

Starten (aus dem Hauptverzeichnis des Repositorys, Variablen gesetzt):

    python -m src.backend.app

Danach antwortet http://127.0.0.1:5001/status mit "OK".
"""

import logging
import os

import waitress
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from src.backend.anmeldung import ist_schluessel_gueltig
from src.backend.datenbank import DatenbankNichtErreichbar, PostgresSpeicher
from src.backend.konfiguration import lade_konfiguration
from src.backend.pruefung import pruefe_messung

# Ein eigener Logger für das Backend. Meldungen landen im Terminal bzw. in
# K3s im Log des Pods (kubectl logs).
logger = logging.getLogger("mowato.backend")


def fehler_antwort(meldung, statuscode):
    """Baut eine JSON-Antwort {"fehler": [meldung]} mit dem Statuscode."""
    # Alle Fehler haben dasselbe Format wie die Prüffehler von /messwerte.
    # So muss ein Client nur eine Art von Fehlerantwort verstehen.
    return jsonify({"fehler": [meldung]}), statuscode


def anmeldung_fehlt(erwarteter_schluessel):
    """Gibt eine 401-Antwort zurück, wenn der Schlüssel fehlt oder falsch ist, sonst None."""
    header = request.headers.get("Authorization")
    if ist_schluessel_gueltig(header, erwarteter_schluessel):
        return None
    # 401 heißt "Unauthorized": Wer bist du? Bitte anmelden.
    return fehler_antwort(
        "Anmeldung fehlt oder Schlüssel ist falsch "
        "(Header: Authorization: Bearer <schlüssel>).", 401)


def registriere_fehlerbehandlung(app):
    """Sorgt dafür, dass auch jeder Fehler als JSON beantwortet wird."""
    # Ohne das schickt Flask bei Fehlern eine HTML-Seite. Ein Client, der
    # JSON erwartet, könnte damit nichts anfangen.

    @app.errorhandler(HTTPException)
    def http_fehler(fehler):
        """Beantwortet 404, 405 usw. mit JSON statt HTML."""
        return fehler_antwort(fehler.description, fehler.code)

    @app.errorhandler(DatenbankNichtErreichbar)
    def datenbank_fehler(fehler):
        """Antwortet mit 503, wenn die Datenbank nicht erreichbar ist."""
        logger.error("Datenbank nicht erreichbar: %s", fehler)
        # 503 heißt "Service Unavailable": später noch einmal versuchen.
        # Den Grund (z. B. Rechnername der Datenbank) verraten wir nicht.
        return fehler_antwort("Datenbank zurzeit nicht erreichbar.", 503)

    @app.errorhandler(Exception)
    def unerwarteter_fehler(fehler):
        """Antwortet mit 500 und schreibt den ganzen Fehler ins Log."""
        # logger.exception schreibt auch den Traceback, also wo genau der
        # Fehler passiert ist. Der Client bekommt nur eine kurze Meldung.
        logger.exception("Unerwarteter Fehler")
        return fehler_antwort("Interner Fehler im Backend.", 500)


def erstelle_app(speicher, konfiguration):
    """Baut die Flask-Anwendung mit Speicher und Konfiguration und gibt sie zurück."""
    # Speicher und Konfiguration kommen von außen, wie die Datenquelle im
    # Frontend und mail_sender in alarm.py. Tests geben einen falschen
    # Speicher hinein, der keine Datenbank braucht.
    app = Flask(__name__)
    registriere_fehlerbehandlung(app)

    @app.route("/status", methods=["GET"])
    def status():
        """Meldet, ob Backend und Datenbank bereit sind (ohne Anmeldung)."""
        # K3s fragt diese Adresse regelmäßig ab. Nur bei 200 schickt es
        # Anfragen an das Backend (readinessProbe in deploy/k3s/).
        if not speicher.ist_erreichbar():
            return jsonify({"status": "FEHLER",
                            "meldung": "Datenbank nicht erreichbar"}), 503
        return jsonify({"status": "OK", "meldung": "Server läuft"}), 200

    @app.route("/messwerte", methods=["POST"])
    def messwerte_annehmen():
        """Nimmt eine Messung als JSON an, prüft sie und speichert sie."""
        fehlende_anmeldung = anmeldung_fehlt(konfiguration.client_schluessel)
        if fehlende_anmeldung is not None:
            return fehlende_anmeldung

        # silent=True: Bei kaputtem JSON gibt Flask None zurück, statt selbst
        # eine Fehlerseite zu schicken. So antworten wir immer mit JSON.
        daten = request.get_json(silent=True)
        if daten is None:
            return fehler_antwort("Der Inhalt ist kein gültiges JSON.", 400)

        fehler = pruefe_messung(daten)
        if fehler:
            # 400 heißt "Bad Request": Der Client hat etwas falsch geschickt.
            return jsonify({"fehler": fehler}), 400

        speicher.speichere_messung(daten)
        # 201 heißt "Created": Es wurde etwas Neues angelegt.
        return jsonify({"meldung": "Messung gespeichert"}), 201

    @app.route("/clients", methods=["GET"])
    def clients():
        """Gibt alle Clients mit ihrer letzten Messung zurück."""
        fehlende_anmeldung = anmeldung_fehlt(konfiguration.lese_schluessel)
        if fehlende_anmeldung is not None:
            return fehlende_anmeldung
        return jsonify(speicher.hole_clients()), 200

    @app.route("/clients/<client_id>/messungen", methods=["GET"])
    def messungen(client_id):
        """Gibt alle Messungen eines Clients zurück, die älteste zuerst."""
        fehlende_anmeldung = anmeldung_fehlt(konfiguration.lese_schluessel)
        if fehlende_anmeldung is not None:
            return fehlende_anmeldung
        try:
            verlauf = speicher.hole_verlauf(client_id)
        except KeyError:
            # 404 heißt "Not Found": Diesen Client gibt es nicht.
            return fehler_antwort(f"Unbekannte Client-ID: {client_id}", 404)
        return jsonify(verlauf), 200

    return app


def main():
    """Liest die Konfiguration, legt die Tabellen an und startet den Server."""
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    try:
        konfiguration = lade_konfiguration(os.environ)
        speicher = PostgresSpeicher(konfiguration.datenbank_url)
        speicher.lege_tabellen_an()
    except (ValueError, DatenbankNichtErreichbar) as fehler:
        # SystemExit beendet das Programm mit Exit-Code 1 und gibt nur die
        # Meldung aus, ohne langen Traceback. K3s startet den Pod dann neu.
        raise SystemExit(f"Backend startet nicht: {fehler}") from fehler
    logger.info("Backend startet auf %s:%s", konfiguration.host,
                konfiguration.port)
    # waitress statt app.run(): app.run() startet den Entwicklungsserver von
    # Flask, der laut Flask-Doku nicht für den Betrieb gedacht ist. waitress
    # ist ein richtiger Server und läuft unter Windows und Linux.
    waitress.serve(erstelle_app(speicher, konfiguration),
                   host=konfiguration.host, port=konfiguration.port)


if __name__ == "__main__":
    main()
