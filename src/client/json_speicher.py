"""Speichert den aktuellen Messstand atomar als JSON."""

import json
import os
import tempfile
from pathlib import Path


def json_datei_standaard(betriebssystem=None):
    """Ermittelt den benutzerbezogenen Speicherort der aktuellen JSON-Messung."""
    betriebssystem = os.name if betriebssystem is None else betriebssystem
    if betriebssystem == "nt":
        basis = os.environ.get(
            "LOCALAPPDATA",
            str(Path.home() / "AppData" / "Local"),
        )
    else:
        basis = os.environ.get(
            "XDG_STATE_HOME",
            str(Path.home() / ".local" / "state"),
        )
    return Path(basis) / "MoWaTo" / "messwerte.json"


def messwerte_json_schreiben(messwerte, json_datei):
    """Schreibt den neuesten Messstand sicher in eine einzelne JSON-Datei."""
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
