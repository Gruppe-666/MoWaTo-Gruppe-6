"""Modul status: berechnet den Status von Messungen und Clients fürs Frontend.

Die Regel für ok/soft/hard steht in alarm.pruefe_wert(). Dieses Modul schreibt
sie nicht neu, sondern wendet sie auf die Messwerte an. So gilt im Agent und
im Frontend dieselbe Regel.
"""

from datetime import datetime, timedelta

from src.client.alarm import HARD, OK, SOFT, pruefe_wert

# Vorläufige Grenzwerte je Messwert, siehe docs/Frontend-Plan.md.
# Festplatte und Prozessanzahl: Standardwerte aus monitoring.py.
# CPU und RAM: noch nicht entschieden.
# Messwerte ohne Eintrag hier (z. B. temperatur_grad) werden nicht bewertet.
GRENZWERTE = {
    "festplatte_prozent": {"softlimit": 80, "hardlimit": 90},
    "prozessanzahl": {"softlimit": 250, "hardlimit": 400},
    "cpu_prozent": {"softlimit": 80, "hardlimit": 95},
    "ram_prozent": {"softlimit": 80, "hardlimit": 95},
}

# Vorläufig: hängt vom Messintervall ab, das noch nicht entschieden ist.
OFFLINE_NACH = timedelta(minutes=5)

# Die Stufen von gut nach schlecht. Je weiter hinten, desto schlechter.
STUFEN_VON_GUT_NACH_SCHLECHT = [OK, SOFT, HARD]


def status_der_messung(messung, grenzwerte=GRENZWERTE):
    """Gibt für jeden bewerteten Messwert einer Messung die Stufe zurück."""
    ergebnis = {}
    for messwert, limits in grenzwerte.items():
        wert = messung.get(messwert)
        if wert is None:
            # Wert nicht verfügbar, z. B. Temperatur unter Windows.
            # Das ist kein Fehler, siehe Entscheidung 0001.
            continue
        ergebnis[messwert] = pruefe_wert(
            wert, limits["softlimit"], limits["hardlimit"])
    return ergebnis


def status_des_clients(letzte_messung, grenzwerte=GRENZWERTE):
    """Gibt die schlechteste Stufe der letzten Messung zurück, ohne Messung None."""
    if letzte_messung is None:
        return None

    schlechteste = OK
    for stufe in status_der_messung(letzte_messung, grenzwerte).values():
        rang = STUFEN_VON_GUT_NACH_SCHLECHT.index(stufe)
        bisher = STUFEN_VON_GUT_NACH_SCHLECHT.index(schlechteste)
        if rang > bisher:
            schlechteste = stufe
    return schlechteste


def ist_offline(letzte_messung, jetzt, offline_nach=OFFLINE_NACH):
    """Prüft, ob die letzte Messung älter als offline_nach ist."""
    # jetzt kommt als Parameter, statt hier datetime.now() aufzurufen.
    # So gehen Tests immer gleich aus, egal wann sie laufen.
    if letzte_messung is None:
        return True
    zeitpunkt = datetime.fromisoformat(letzte_messung["zeitpunkt"])
    return jetzt - zeitpunkt > offline_nach
