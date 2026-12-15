"""Modul app: das Backend (Flask). Nimmt Messwerte an und gibt sie heraus.

Die Clients schicken ihre Messungen per POST an /messwerte. Das Backend prüft
sie und speichert sie über einen Speicher (siehe datenbank.py). Das Frontend
fragt die Daten über GET /clients und GET /clients/<id>/messungen ab. Die
Antworten haben dasselbe Format wie src/frontend/mockdaten.json.
Beschreibung aller Endpunkte: docs/API.md.

Starten (aus dem Hauptverzeichnis des Repositorys):

    MOWATO_DATENBANK_URL=postgresql://... python -m src.backend.app

Danach antwortet http://127.0.0.1:5001/status mit "OK".
"""

import os
from datetime import datetime

from flask import Flask, jsonify, request

from src.backend.datenbank import PostgresSpeicher

# Port 5000 nutzt schon das Frontend. So können beide gleichzeitig laufen.
STANDARD_PORT = 5001

# Felder mit Text, die in jeder Messung vorkommen und nicht leer sein dürfen.
TEXTFELDER = ["client_id", "rechnername", "betriebssystem"]

# Felder mit Prozentwerten: eine Zahl von 0 bis 100.
PROZENTFELDER = ["festplatte_prozent", "cpu_prozent", "ram_prozent"]


def ist_zahl(wert):
    """Gibt True zurück, wenn der Wert eine Zahl ist (int oder float)."""
    # Vorsicht: In Python ist True eine Zahl (True == 1). Ein Client, der
    # "cpu_prozent": true schickt, hat aber einen Fehler. Darum extra prüfen.
    if isinstance(wert, bool):
        return False
    return isinstance(wert, (int, float))


def pruefe_zeitpunkt(wert):
    """Prüft den Zeitpunkt und gibt eine Fehlermeldung oder None zurück."""
    if not isinstance(wert, str):
        return "zeitpunkt muss ein Text sein, z. B. 2026-12-10T09:00:00."
    try:
        zeitpunkt = datetime.fromisoformat(wert)
    except ValueError:
        return f"zeitpunkt '{wert}' ist kein gültiges Datum im ISO-Format."
    # Das Frontend rechnet zurzeit mit Zeiten ohne Zeitzone. Gemischte Werte
    # ließen sich nicht vergleichen. Siehe docs/Offene-Fragen-Client.md, 6.
    if zeitpunkt.tzinfo is not None:
        return "zeitpunkt darf (noch) keine Zeitzone enthalten."
    return None


def pruefe_messung(daten):
    """Prüft eine Messung und gibt die Liste der Fehler zurück (leer = gültig)."""
    # Wir sammeln alle Fehler statt beim ersten aufzuhören. So sieht der
    # Client auf einen Blick alles, was er reparieren muss.
    if not isinstance(daten, dict):
        return ["Die Messung muss ein JSON-Objekt sein."]

    fehler = []
    for feld in TEXTFELDER:
        wert = daten.get(feld)
        if not isinstance(wert, str) or wert.strip() == "":
            fehler.append(f"{feld} fehlt oder ist leer.")

    if "zeitpunkt" not in daten:
        fehler.append("zeitpunkt fehlt.")
    else:
        meldung = pruefe_zeitpunkt(daten["zeitpunkt"])
        if meldung is not None:
            fehler.append(meldung)

    for feld in PROZENTFELDER:
        wert = daten.get(feld)
        if not ist_zahl(wert) or not 0 <= wert <= 100:
            fehler.append(f"{feld} muss eine Zahl von 0 bis 100 sein.")

    prozessanzahl = daten.get("prozessanzahl")
    if (isinstance(prozessanzahl, bool) or not isinstance(prozessanzahl, int)
            or prozessanzahl < 0):
        fehler.append("prozessanzahl muss eine ganze Zahl ab 0 sein.")

    # Die Temperatur ist Pflicht, darf aber null sein: Unter Windows ist sie
    # ohne Adminrechte nicht lesbar (siehe docs/Offene-Fragen-Client.md, 3).
    if "temperatur_grad" not in daten:
        fehler.append("temperatur_grad fehlt (null ist erlaubt).")
    elif daten["temperatur_grad"] is not None and not ist_zahl(
            daten["temperatur_grad"]):
        fehler.append("temperatur_grad muss eine Zahl oder null sein.")

    return fehler


def speicher_aus_umgebung():
    """Baut den PostgresSpeicher mit der URL aus MOWATO_DATENBANK_URL."""
    url = os.environ.get("MOWATO_DATENBANK_URL")
    if not url:
        raise ValueError(
            "Umgebungsvariable MOWATO_DATENBANK_URL fehlt, z. B. "
            "postgresql://mowato:PASSWORT@localhost:5432/mowato")
    return PostgresSpeicher(url)


def erstelle_app(speicher):
    """Baut die Flask-Anwendung mit dem übergebenen Speicher und gibt sie zurück."""
    # Der Speicher kommt von außen, wie die Datenquelle im Frontend und
    # mail_sender in alarm.py. Tests geben einen falschen Speicher hinein,
    # der keine Datenbank braucht.
    app = Flask(__name__)

    @app.route("/status", methods=["GET"])
    def status():
        """Antwortet mit OK, solange der Server läuft."""
        return jsonify({"status": "OK", "meldung": "Server läuft"}), 200

    @app.route("/messwerte", methods=["POST"])
    def messwerte_annehmen():
        """Nimmt eine Messung als JSON an, prüft sie und speichert sie."""
        # silent=True: Bei kaputtem JSON gibt Flask None zurück, statt selbst
        # eine Fehlerseite zu schicken. So antworten wir immer mit JSON.
        daten = request.get_json(silent=True)
        if daten is None:
            return jsonify({"fehler": ["Der Inhalt ist kein gültiges JSON."]}), 400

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
        return jsonify(speicher.hole_clients()), 200

    @app.route("/clients/<client_id>/messungen", methods=["GET"])
    def messungen(client_id):
        """Gibt alle Messungen eines Clients zurück, die älteste zuerst."""
        try:
            verlauf = speicher.hole_verlauf(client_id)
        except KeyError:
            # 404 heißt "Not Found": Diesen Client gibt es nicht.
            return jsonify(
                {"fehler": [f"Unbekannte Client-ID: {client_id}"]}), 404
        return jsonify(verlauf), 200

    return app


def main():
    """Verbindet sich mit der Datenbank, legt die Tabellen an und startet."""
    speicher = speicher_aus_umgebung()
    speicher.lege_tabellen_an()
    erstelle_app(speicher).run(port=STANDARD_PORT)


if __name__ == "__main__":
    main()
