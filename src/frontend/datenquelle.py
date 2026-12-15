"""Modul datenquelle: liefert dem Frontend Clients und ihre Messungen.

Die Seiten des Frontends holen ihre Daten nie direkt, sondern immer über eine
Datenquelle. Es gibt zwei mit denselben Methoden:

- MockDatenquelle liest erfundene Daten aus einer JSON-Datei.
- ApiDatenquelle fragt das Backend (siehe docs/API.md).

Siehe docs/Frontend-Plan.md.
"""

import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

# Die Mock-Daten liegen im selben Ordner wie dieses Modul. Path(__file__) ist
# der Pfad dieser Datei; so klappt es egal, aus welchem Ordner man startet.
STANDARD_MOCKDATEI = Path(__file__).parent / "mockdaten.json"


def zeitpunkt_von(messung):
    """Gibt den Zeitpunkt einer Messung als datetime zurück."""
    return datetime.fromisoformat(messung["zeitpunkt"])


def sortiere_nach_zeit(messungen):
    """Gibt die Messungen nach Zeitpunkt sortiert zurück, die älteste zuerst."""
    return sorted(messungen, key=zeitpunkt_von)


class MockDatenquelle:
    """Liest erfundene Clients und Messungen aus einer JSON-Datei."""

    def __init__(self, pfad=STANDARD_MOCKDATEI):
        """Merkt sich den Pfad. Gelesen wird die Datei erst beim Abfragen."""
        self.pfad = Path(pfad)

    def _lade_clients(self):
        """Liest die JSON-Datei und gibt die Liste der Clients zurück."""
        # Der Unterstrich am Anfang zeigt: Diese Methode ist nur für den
        # internen Gebrauch. Die Seiten rufen nur hole_clients() und
        # hole_verlauf() auf, die es später auch in der ApiDatenquelle gibt.
        with open(self.pfad, encoding="utf-8") as datei:
            daten = json.load(datei)
        return daten["clients"]

    def hole_clients(self):
        """Gibt alle Clients mit ihrer letzten Messung zurück."""
        ergebnis = []
        for client in self._lade_clients():
            messungen = sortiere_nach_zeit(client["messungen"])
            if messungen:
                letzte_messung = messungen[-1]
            else:
                letzte_messung = None
            ergebnis.append({
                "id": client["id"],
                "rechnername": client["rechnername"],
                "betriebssystem": client["betriebssystem"],
                "letzte_messung": letzte_messung,
            })
        return ergebnis

    def hole_verlauf(self, client_id):
        """Gibt alle Messungen eines Clients nach Zeit sortiert zurück."""
        for client in self._lade_clients():
            if client["id"] == client_id:
                return sortiere_nach_zeit(client["messungen"])
        raise KeyError(f"Unbekannte Client-ID: {client_id}")


# --- Echte Daten vom Backend ---------------------------------------------

# So viele Sekunden wartet das Frontend höchstens auf das Backend.
TIMEOUT_SEKUNDEN = 5


class BackendFehler(Exception):
    """Das Backend ist nicht erreichbar oder antwortet mit einem Fehler."""


def hole_json_per_http(url, schluessel):
    """Fragt die URL mit GET ab und gibt (Statuscode, JSON-Daten) zurück."""
    anfrage = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {schluessel}",
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(anfrage, timeout=TIMEOUT_SEKUNDEN) as antwort:
            return antwort.status, json.load(antwort)
    except urllib.error.HTTPError as fehler:
        # urlopen wirft bei 4xx/5xx einen Fehler. Für uns ist das eine ganz
        # normale Antwort mit Statuscode, z. B. 404 für einen unbekannten Client.
        return fehler.code, None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as fehler:
        # Kein Server, falsche Adresse, keine Antwort in der Zeit, kein JSON.
        raise BackendFehler(f"Backend nicht erreichbar: {fehler}") from fehler


class ApiDatenquelle:
    """Holt Clients und Messungen per HTTP vom Backend."""

    def __init__(self, basis_url, schluessel, hole_json=hole_json_per_http):
        """Merkt sich Adresse, Lese-Schlüssel und die Funktion für Anfragen."""
        # hole_json kommt von außen, wie mail_sender in alarm.py. Tests geben
        # eine Attrappe hinein und brauchen so kein echtes Netzwerk.
        # rstrip("/"): "http://x/" und "http://x" sollen gleich funktionieren.
        self.basis_url = basis_url.rstrip("/")
        self.schluessel = schluessel
        self.hole_json = hole_json

    def _hole(self, pfad):
        """Fragt einen Pfad beim Backend ab und gibt (Statuscode, Daten) zurück."""
        return self.hole_json(self.basis_url + pfad, self.schluessel)

    def hole_clients(self):
        """Gibt alle Clients mit ihrer letzten Messung zurück."""
        status, daten = self._hole("/clients")
        if status != 200:
            raise BackendFehler(f"Backend antwortet bei /clients mit {status}.")
        return daten

    def hole_verlauf(self, client_id):
        """Gibt alle Messungen eines Clients nach Zeit sortiert zurück."""
        # quote() macht Sonderzeichen in der ID URL-tauglich, z. B. wird aus
        # "pc 1" der Text "pc%201". safe="" kodiert auch "/".
        pfad = f"/clients/{urllib.parse.quote(client_id, safe='')}/messungen"
        status, daten = self._hole(pfad)
        if status == 404:
            # Wie bei der MockDatenquelle: unbekannte ID ergibt KeyError.
            raise KeyError(f"Unbekannte Client-ID: {client_id}")
        if status != 200:
            raise BackendFehler(f"Backend antwortet bei {pfad} mit {status}.")
        return daten
