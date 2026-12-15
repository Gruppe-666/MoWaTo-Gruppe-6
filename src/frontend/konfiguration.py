"""Modul konfiguration: liest die Einstellungen des Frontends aus der Umgebung.

Wie im Backend (src/backend/konfiguration.py) steht alles, was sich zwischen
Laptop und K3s unterscheidet, in Umgebungsvariablen und nicht im Code. Die
Werte werden beim Start einmal gelesen und geprüft. Fehlt etwas, startet das
Frontend gar nicht erst, statt später bei der ersten Anfrage abzustürzen.
Übersicht aller Variablen: docs/Frontend-Plan.md#konfiguration.
"""

from dataclasses import dataclass

MOCK = "mock"
API = "api"
ERLAUBTE_DATENQUELLEN = [MOCK, API]

STANDARD_HOST = "127.0.0.1"
# Port 5001 nutzt das Backend. So können beide gleichzeitig laufen.
STANDARD_PORT = 5000
# So lange merkt sich das Frontend eine Antwort des Backends. Mehrere offene
# Browser fragen dann nicht jeder einzeln, sondern teilen sich eine Antwort.
STANDARD_ZWISCHENSPEICHER_SEKUNDEN = 5

# Texte, die als "ja" gelten, z. B. MOWATO_HINTER_PROXY=1.
JA_WERTE = ["1", "ja", "true", "yes", "on"]


# @dataclass schreibt __init__ für uns, wie im Backend.
@dataclass
class Konfiguration:
    """Alle Einstellungen, die das Frontend zum Starten braucht."""

    datenquelle: str = MOCK
    backend_url: str = ""
    lese_schluessel: str = ""
    host: str = STANDARD_HOST
    port: int = STANDARD_PORT
    zwischenspeicher_sekunden: int = STANDARD_ZWISCHENSPEICHER_SEKUNDEN
    hinter_proxy: bool = False


def lies_ganze_zahl(umgebung, name, standard, kleinster_wert):
    """Gibt die Variable als ganze Zahl zurück, ohne Angabe den Standardwert."""
    text = umgebung.get(name, "").strip()
    if text == "":
        return standard
    try:
        zahl = int(text)
    except ValueError:
        raise ValueError(
            f"Umgebungsvariable {name} muss eine ganze Zahl sein, "
            f"nicht '{text}'.") from None
    if zahl < kleinster_wert:
        raise ValueError(
            f"Umgebungsvariable {name} muss mindestens {kleinster_wert} sein.")
    return zahl


def lies_ja_nein(umgebung, name):
    """Gibt True zurück, wenn die Variable z. B. '1' oder 'ja' enthält."""
    return umgebung.get(name, "").strip().lower() in JA_WERTE


def lade_konfiguration(umgebung):
    """Baut die Konfiguration des Frontends aus den Umgebungsvariablen."""
    # umgebung ist im Betrieb os.environ, im Test ein normales dict.
    datenquelle = umgebung.get("MOWATO_DATENQUELLE", MOCK).strip() or MOCK
    if datenquelle not in ERLAUBTE_DATENQUELLEN:
        raise ValueError(
            f"Unbekannte Datenquelle '{datenquelle}'. "
            f"Erlaubt sind {', '.join(ERLAUBTE_DATENQUELLEN)}.")

    backend_url = umgebung.get("MOWATO_BACKEND_URL", "").strip()
    lese_schluessel = umgebung.get("MOWATO_LESE_SCHLUESSEL", "").strip()
    if datenquelle == API and (backend_url == "" or lese_schluessel == ""):
        raise ValueError(
            "Für MOWATO_DATENQUELLE=api müssen MOWATO_BACKEND_URL und "
            "MOWATO_LESE_SCHLUESSEL gesetzt sein.")

    return Konfiguration(
        datenquelle=datenquelle,
        backend_url=backend_url,
        lese_schluessel=lese_schluessel,
        host=umgebung.get("MOWATO_HOST", STANDARD_HOST).strip() or STANDARD_HOST,
        port=lies_ganze_zahl(umgebung, "MOWATO_PORT", STANDARD_PORT,
                             kleinster_wert=1),
        # 0 ist erlaubt und heißt: nichts zwischenspeichern.
        zwischenspeicher_sekunden=lies_ganze_zahl(
            umgebung, "MOWATO_ZWISCHENSPEICHER_SEKUNDEN",
            STANDARD_ZWISCHENSPEICHER_SEKUNDEN, kleinster_wert=0),
        hinter_proxy=lies_ja_nein(umgebung, "MOWATO_HINTER_PROXY"),
    )
