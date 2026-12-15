"""Modul konfiguration: liest die Einstellungen des Agenten aus config.json.

Die Datei liegt im Datenordner (siehe pfade.py) und ist optional. Fehlt sie,
gelten die Standardwerte unten. Steht in der Datei nur ein Teil der
Einstellungen, gilt für den Rest ebenfalls der Standardwert.

Beispiel config.json:

    {
      "backend_url": "http://192.168.56.10:5001",
      "grenzwerte": {"cpu_prozent": {"softlimit": 70, "hardlimit": 90}}
    }

Schlüssel und Passwörter (client_schluessel, Mailserver) gehören nur in
diese lokale Datei, nie ins Repository.
"""

import copy
import json
import socket
from pathlib import Path

# Vorläufige Grenzwerte, dieselben wie im Frontend (src/frontend/status.py).
# Die Temperaturgrenzen sind ein erster Vorschlag und noch nicht beschlossen.
STANDARD_GRENZWERTE = {
    "festplatte_prozent": {"softlimit": 80, "hardlimit": 90},
    "prozessanzahl": {"softlimit": 250, "hardlimit": 400},
    "cpu_prozent": {"softlimit": 80, "hardlimit": 95},
    "ram_prozent": {"softlimit": 80, "hardlimit": 95},
    "temperatur_grad": {"softlimit": 80, "hardlimit": 90},
}

STANDARD_KONFIGURATION = {
    # Adresse des Backends (Port 5001, siehe docs/API.md).
    "backend_url": "http://127.0.0.1:5001",
    # Schlüssel für die Anmeldung beim Backend. Muss zu
    # MOWATO_CLIENT_SCHLUESSEL im Backend passen. Geheim: nie committen.
    "client_schluessel": None,
    # None heißt: Rechnername als Client-ID verwenden (Entscheidung 0009).
    "client_id": None,
    # Wie viele Prozesse je Liste (nach CPU, nach RAM) mitgeschickt werden.
    "prozesslimit": 5,
    "grenzwerte": STANDARD_GRENZWERTE,
    # None heißt: keine Mail. Sonst ein Dictionary wie in alarm.sende_email.
    "mail": None,
}


def konfiguration_laden(datei):
    """Liest config.json und ergänzt fehlende Einstellungen mit Standardwerten."""
    # deepcopy, damit niemand aus Versehen die Standardwerte selbst ändert.
    konfiguration = copy.deepcopy(STANDARD_KONFIGURATION)

    datei = Path(datei)
    if not datei.exists():
        return konfiguration

    try:
        eigene = json.loads(datei.read_text(encoding="utf-8"))
    except json.JSONDecodeError as fehler:
        raise ValueError(f"{datei} ist kein gültiges JSON: {fehler}") from fehler
    if not isinstance(eigene, dict):
        raise TypeError(f"{datei} muss ein JSON-Objekt {{...}} enthalten.")

    unbekannt = set(eigene) - set(STANDARD_KONFIGURATION)
    if unbekannt:
        raise ValueError(
            f"Unbekannte Einstellung in {datei}: {', '.join(sorted(unbekannt))}")

    # Grenzwerte einzeln übernehmen: Wer nur cpu_prozent ändert, behält die
    # Standardwerte für alle anderen Messwerte.
    eigene_grenzwerte = eigene.pop("grenzwerte", {})
    konfiguration.update(eigene)
    konfiguration["grenzwerte"].update(eigene_grenzwerte)
    grenzwerte_pruefen(konfiguration["grenzwerte"])
    return konfiguration


def grenzwerte_pruefen(grenzwerte):
    """Prüft, dass jedes Softlimit kleiner als sein Hardlimit ist.

    Sonst würde erst alarm.pruefe_wert() mitten im Lauf abbrechen. Hier
    fällt der Tippfehler gleich beim Start auf, mit verständlicher Meldung.
    """
    for messwert, limits in grenzwerte.items():
        if limits["softlimit"] >= limits["hardlimit"]:
            raise ValueError(
                f"Grenzwert {messwert}: softlimit ({limits['softlimit']}) muss "
                f"kleiner als hardlimit ({limits['hardlimit']}) sein.")


def client_id_ermitteln(konfiguration):
    """Gibt die Client-ID aus der Konfiguration oder den Rechnernamen zurück."""
    return konfiguration["client_id"] or socket.gethostname()


def beispiel_konfiguration_schreiben(datei):
    """Legt eine config.json mit allen Standardwerten an, falls sie fehlt."""
    datei = Path(datei)
    if datei.exists():
        return False
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(
        json.dumps(STANDARD_KONFIGURATION, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return True
