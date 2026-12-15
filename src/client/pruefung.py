"""Modul pruefung: prüft eine Nachricht gegen die Grenzwerte.

Die eigentliche Arbeit (Stufe bestimmen, Log, Mail) macht alarm_pruefen()
aus alarm.py. Dieses Modul ruft es nur für jeden Messwert einmal auf.
"""

from src.client.alarm import alarm_pruefen, sende_email

# Text für die Alarmmeldung je Messwert.
BESCHREIBUNGEN = {
    "festplatte_prozent": "Festplattenbelegung in % (vollstes Laufwerk)",
    "prozessanzahl": "Anzahl laufender Prozesse",
    "cpu_prozent": "CPU-Auslastung in %",
    "ram_prozent": "RAM-Auslastung in %",
    "temperatur_grad": "CPU-Temperatur in °C",
}


def grenzwerte_pruefen(nachricht, grenzwerte, logdatei,
                       mail_einstellungen=None, mail_sender=sende_email):
    """Prüft alle Messwerte mit Grenzwert und gibt die Stufe je Messwert zurück."""
    stufen = {}
    for messwert, limits in grenzwerte.items():
        wert = nachricht.get(messwert)
        # Die Temperatur ist z. B. unter Windows ohne Adminrechte None.
        # Einen fehlenden Wert kann man nicht prüfen.
        if wert is None:
            continue
        stufen[messwert] = alarm_pruefen(
            wert,
            limits["softlimit"],
            limits["hardlimit"],
            BESCHREIBUNGEN.get(messwert, messwert),
            logdatei=str(logdatei),
            mail_einstellungen=mail_einstellungen,
            mail_sender=mail_sender,
        )
    return stufen
