"""Modul nachricht: baut aus den Messwerten die Nachricht für das Backend.

Das Backend erwartet die Felder aus docs/API.md flach auf oberster Ebene
(Entscheidung 0006). Alle übrigen Messwerte schicken wir unter "details" mit.
Das Backend erlaubt zusätzliche Felder, speichert sie aber noch nicht.
"""


def hoechste_festplattenbelegung(festplatten):
    """Gibt die Belegung der vollsten Festplatte in Prozent zurück.

    Wir nehmen das vollste Laufwerk, damit auch ein volles Datenlaufwerk
    einen Alarm auslöst, nicht nur C:\\ oder / (Entscheidung 0009).
    """
    if not festplatten:
        raise ValueError("Es wurde keine Festplatte gefunden.")
    return max(festplatte["auslastung_prozent"] for festplatte in festplatten)


def nachricht_bauen(messwerte, client_id):
    """Wandelt die Messwerte aus messung.alles_messen() ins API-Format um."""
    return {
        "client_id": client_id,
        "rechnername": messwerte["system"]["rechnername"],
        "betriebssystem": messwerte["system"]["betriebssystem"],
        "zeitpunkt": messwerte["zeitpunkt"],
        "festplatte_prozent": hoechste_festplattenbelegung(messwerte["festplatten"]),
        "prozessanzahl": messwerte["prozesse"]["anzahl"],
        "cpu_prozent": messwerte["cpu"]["auslastung_prozent"],
        "ram_prozent": messwerte["ram"]["auslastung_prozent"],
        "temperatur_grad": messwerte["temperatur"]["cpu_grad"],
        "details": messwerte,
    }
