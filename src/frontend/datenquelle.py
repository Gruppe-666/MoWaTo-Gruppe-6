"""Modul datenquelle: liefert dem Frontend Clients und ihre Messungen.

Die Seiten des Frontends holen ihre Daten nie direkt, sondern immer über eine
Datenquelle. Zurzeit gibt es nur die MockDatenquelle, die erfundene Daten aus
einer JSON-Datei liest. Später kommt eine ApiDatenquelle mit denselben Methoden
dazu, die das Backend fragt. Siehe docs/Frontend-Plan.md.
"""

import json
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
