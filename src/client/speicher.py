"""Modul speicher: schreibt JSON-Dateien sicher und verwaltet den Puffer.

Der Puffer ist ein Ordner mit einer JSON-Datei je Messung, die das Backend
noch nicht bekommen hat (z. B. weil es nicht erreichbar war). Beim nächsten
Lauf schickt versand.py sie nach.
"""

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

# Höchstens so viele Messungen puffern: eine pro Minute, eine Woche lang.
# Danach werden die ältesten gelöscht, damit die Festplatte nicht vollläuft.
PUFFER_HOECHSTANZAHL = 7 * 24 * 60


def json_atomar_schreiben(daten, datei):
    """Schreibt Daten als JSON so, dass nie eine halbe Datei entsteht.

    Erst wird in eine temporäre Datei geschrieben, dann wird sie mit
    os.replace() in einem Schritt umbenannt. Stürzt das Programm mitten im
    Schreiben ab, bleibt die alte Datei unverändert.
    """
    datei = Path(datei)
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei_nr, temporaer = tempfile.mkstemp(dir=datei.parent, suffix=".tmp")
    try:
        with os.fdopen(datei_nr, "w", encoding="utf-8") as ausgabe:
            json.dump(daten, ausgabe, ensure_ascii=False, indent=2)
        os.replace(temporaer, datei)
    finally:
        if os.path.exists(temporaer):
            os.remove(temporaer)


def messung_puffern(nachricht, pufferordner):
    """Legt eine Messung als eigene Datei im Puffer ab und gibt den Pfad zurück."""
    pufferordner = Path(pufferordner)
    pufferordner.mkdir(parents=True, exist_ok=True)

    # Der Dateiname beginnt mit Datum und Uhrzeit bis auf die Mikrosekunde
    # (%f). So ergibt alphabetisch sortieren die zeitliche Reihenfolge, auch
    # bei mehreren Messungen in derselben Sekunde. mkstemp hängt noch
    # zufällige Zeichen an, damit nie zwei Messungen dieselbe Datei bekommen.
    stempel = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    datei_nr, name = tempfile.mkstemp(
        dir=pufferordner, prefix=f"messung-{stempel}-", suffix=".json")
    os.close(datei_nr)
    json_atomar_schreiben(nachricht, name)

    puffer_begrenzen(pufferordner)
    return Path(name)


def gepufferte_dateien(pufferordner):
    """Gibt alle gepufferten Messungen zurück, die älteste zuerst."""
    pufferordner = Path(pufferordner)
    if not pufferordner.exists():
        return []
    return sorted(pufferordner.glob("messung-*.json"))


def puffer_begrenzen(pufferordner, hoechstanzahl=PUFFER_HOECHSTANZAHL):
    """Löscht die ältesten Messungen, wenn der Puffer zu voll ist."""
    dateien = gepufferte_dateien(pufferordner)
    zu_viele = len(dateien) - hoechstanzahl
    for datei in dateien[:max(0, zu_viele)]:
        datei.unlink(missing_ok=True)
