"""Gemeinsame Fixtures für die Client-Tests.

pytest lädt conftest.py automatisch. Jeder Test kann die Fixtures unten als
Parameter anfordern, ohne sie zu importieren.
"""

import pytest


@pytest.fixture
def beispiel_messwerte():
    """Gibt Messwerte zurück, wie sie messung.alles_messen() liefert."""
    return {
        "zeitpunkt": "2026-12-15T10:00:00",
        "system": {
            "rechnername": "pc-test",
            "betriebssystem": "Linux",
            "betriebssystemversion": "6.8.0",
            "betriebssystem_build": "#1 SMP",
            "architektur": "x86_64",
            "prozessor": None,
            "python_version": "3.14.0",
        },
        "cpu": {
            "auslastung_prozent": 35.0,
            "auslastung_je_kern_prozent": [30.0, 40.0],
            "kerne_physisch": 2,
            "kerne_logisch": 2,
            "frequenz_mhz": 2400,
            "frequenz_max_mhz": 4200,
            "lastdurchschnitt": [0.5, 0.4, 0.3],
        },
        "ram": {
            "gesamt_gib": 16.0,
            "verfuegbar_gib": 6.0,
            "belegt_gib": 10.0,
            "auslastung_prozent": 62.5,
            "swap_gesamt_gib": 4.0,
            "swap_belegt_gib": 0.0,
            "swap_auslastung_prozent": 0.0,
        },
        "festplatten": [
            {"pfad": "/", "geraet": "/dev/sda1", "dateisystem": "ext4",
             "gesamt_gib": 100.0, "belegt_gib": 50.0, "frei_gib": 50.0,
             "auslastung_prozent": 50.0},
            {"pfad": "/daten", "geraet": "/dev/sdb1", "dateisystem": "ext4",
             "gesamt_gib": 100.0, "belegt_gib": 85.0, "frei_gib": 15.0,
             "auslastung_prozent": 85.0},
        ],
        "netzwerk": {
            "gesendet_mib": 10.0,
            "empfangen_mib": 20.0,
            "fehler_eingehend": 0,
            "fehler_ausgehend": 0,
            "karten": [],
        },
        "prozesse": {
            "anzahl": 120,
            "nach_cpu": [{"pid": 7, "name": "rechner", "benutzer": "anna",
                          "cpu_prozent": 12.5, "ram_prozent": 1.0}],
            "nach_ram": [{"pid": 8, "name": "browser", "benutzer": "anna",
                          "cpu_prozent": 1.0, "ram_prozent": 20.0}],
        },
        "benutzer": [{"name": "anna", "terminal": "tty1", "host": None,
                      "angemeldet_seit": "2026-12-15T08:00:00"}],
        "laufzeit": {"startzeit": "2026-12-15T08:00:00", "laufzeit_sekunden": 7200},
        "akku": None,
        "temperatur": {"cpu_grad": 55.0, "werte": [], "hinweis": None},
    }
