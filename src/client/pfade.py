"""Ermittelt die benutzerbezogenen Standardordner des MoWaTo-Clients.

Alle Module nutzen diese Funktionen, damit Messwerte und Logs unter Windows
und Linux immer im selben Ordner landen.
"""

import os
from pathlib import Path


def datenordner_standard(betriebssystem=None):
    """Liefert den MoWaTo-Ordner im Benutzerprofil.

    Windows: %LOCALAPPDATA%\\MoWaTo
    Linux:   $XDG_STATE_HOME/MoWaTo (sonst ~/.local/state/MoWaTo)
    """
    if betriebssystem is None:
        betriebssystem = os.name

    if betriebssystem == "nt":
        basis = os.environ.get("LOCALAPPDATA")
        if not basis:
            basis = Path.home() / "AppData" / "Local"
    else:
        basis = os.environ.get("XDG_STATE_HOME")
        if not basis:
            basis = Path.home() / ".local" / "state"

    return Path(basis) / "MoWaTo"


def logordner_standard(betriebssystem=None):
    """Liefert den Ordner fuer alle Logdateien des Clients."""
    return datenordner_standard(betriebssystem) / "logs"
