"""Gemeinsame Fixtures für alle Backend-Tests.

pytest lädt eine Datei namens conftest.py automatisch. Fixtures, die hier
stehen, kann jeder Test in diesem Ordner als Parameter anfordern, ohne sie
zu importieren.
"""

import pytest


@pytest.fixture
def messung():
    """Gibt eine gültige Messung zurück, wie sie ein Client schickt."""
    # Jeder Test bekommt ein frisches dict. Ändert ein Test etwas, merkt der
    # nächste Test nichts davon. Ändern geht z. B. mit
    # messung | {"cpu_prozent": 200}   (gibt ein neues dict zurück)
    return {
        "client_id": "pc-labor-01",
        "rechnername": "pc-labor-01",
        "betriebssystem": "Windows",
        "zeitpunkt": "2026-12-10T09:00:00",
        "festplatte_prozent": 72.5,
        "prozessanzahl": 180,
        "cpu_prozent": 35.0,
        "ram_prozent": 61.2,
        "temperatur_grad": None,
    }
