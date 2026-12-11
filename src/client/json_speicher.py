"""Speichert den aktuellen Messstand atomar als JSON."""

import json
import os
import tempfile
from pathlib import Path

if __package__:
    from .pfade import datenordner_standard
else:
    from pfade import datenordner_standard


def json_datei_standard(betriebssystem=None):
    """Ermittelt den benutzerbezogenen Speicherort der aktuellen JSON-Messung."""
    return datenordner_standard(betriebssystem) / "messwerte.json"


def messwerte_json_schreiben(messwerte, json_datei):
    """Schreibt den neuesten Messstand sicher in eine einzelne JSON-Datei.

    Erst wird in eine temporaere Datei geschrieben, dann wird sie mit
    os.replace() in einem Schritt umbenannt. So liest niemand eine halb
    geschriebene Datei.
    """
    json_datei = Path(json_datei)
    json_datei.parent.mkdir(parents=True, exist_ok=True)
    temporaere_datei = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=json_datei.parent,
            prefix="messwerte-",
            suffix=".tmp",
            delete=False,
        ) as datei:
            temporaere_datei = Path(datei.name)
            json.dump(messwerte, datei, ensure_ascii=False, indent=2)
            datei.write("\n")
        os.replace(temporaere_datei, json_datei)
    finally:
        if temporaere_datei is not None and temporaere_datei.exists():
            temporaere_datei.unlink()
