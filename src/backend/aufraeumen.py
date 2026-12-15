"""Modul aufraeumen: löscht Messungen, die älter als die Aufbewahrungsdauer sind.

Läuft nicht im Backend selbst, sondern als eigener kurzer Befehl. In K3s
startet ihn ein CronJob jede Nacht (deploy/k3s/50-aufraeumen.yaml). Von Hand:

    python -m src.backend.aufraeumen

Braucht MOWATO_DATENBANK_URL, optional MOWATO_AUFBEWAHRUNG_TAGE (Standard 30).
Siehe docs/entscheidungen/0008-aufbewahrung-messwerte.md.
"""

import os
from datetime import datetime

from src.backend.datenbank import DatenbankNichtErreichbar, PostgresSpeicher
from src.backend.konfiguration import lies_aufbewahrung_tage, lies_pflichtwert


def raeume_auf(speicher, tage, jetzt):
    """Löscht alte Messungen und gibt eine Meldung für das Log zurück."""
    anzahl = speicher.loesche_alte_messungen(tage, jetzt)
    return f"{anzahl} Messungen gelöscht, die älter als {tage} Tage waren."


def main(umgebung=None, uhr=datetime.now):
    """Liest die Einstellungen, räumt auf und gibt das Ergebnis aus."""
    if umgebung is None:
        umgebung = os.environ
    try:
        url = lies_pflichtwert(umgebung, "MOWATO_DATENBANK_URL")
        tage = lies_aufbewahrung_tage(umgebung)
        meldung = raeume_auf(PostgresSpeicher(url), tage, uhr())
    except (ValueError, DatenbankNichtErreichbar) as fehler:
        # Exit-Code 1: K3s zeigt den CronJob-Lauf dann als fehlgeschlagen.
        raise SystemExit(f"Aufräumen fehlgeschlagen: {fehler}") from fehler
    print(meldung)
    return meldung


if __name__ == "__main__":
    main()
