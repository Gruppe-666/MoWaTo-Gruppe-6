"""Modul konfiguration: liest die Einstellungen des Backends aus der Umgebung.

Alles, was sich zwischen Laptop, CI und K3s unterscheidet (Datenbank,
Schlüssel, Port), steht nicht im Code, sondern in Umgebungsvariablen. So
landen keine Passwörter im Repository. Übersicht aller Variablen:
docs/API.md#konfiguration.
"""

from dataclasses import dataclass

# Kürzere Schlüssel lassen sich zu leicht erraten.
MINDESTLAENGE_SCHLUESSEL = 16

STANDARD_HOST = "127.0.0.1"
# Port 5000 nutzt schon das Frontend. So können beide gleichzeitig laufen.
STANDARD_PORT = 5001
STANDARD_AUFBEWAHRUNG_TAGE = 30


# @dataclass schreibt __init__ für uns: Konfiguration(datenbank_url=..., ...)
# legt ein Objekt mit genau diesen Feldern an. Gelesen wird mit
# konfiguration.port statt konfiguration["port"].
@dataclass
class Konfiguration:
    """Alle Einstellungen, die der Server zum Starten braucht."""

    datenbank_url: str
    client_schluessel: str
    lese_schluessel: str
    host: str = STANDARD_HOST
    port: int = STANDARD_PORT


def lies_pflichtwert(umgebung, name):
    """Gibt den Wert der Variable zurück oder wirft ValueError, wenn sie fehlt."""
    wert = umgebung.get(name, "").strip()
    if wert == "":
        raise ValueError(f"Umgebungsvariable {name} fehlt.")
    return wert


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


def lies_schluessel(umgebung, name):
    """Gibt den Schlüssel zurück, wenn er gesetzt und lang genug ist."""
    schluessel = lies_pflichtwert(umgebung, name)
    if len(schluessel) < MINDESTLAENGE_SCHLUESSEL:
        raise ValueError(
            f"Umgebungsvariable {name} ist zu kurz, mindestens "
            f"{MINDESTLAENGE_SCHLUESSEL} Zeichen.")
    return schluessel


def lies_aufbewahrung_tage(umgebung):
    """Gibt zurück, wie viele Tage Messungen aufbewahrt werden (Standard 30)."""
    return lies_ganze_zahl(umgebung, "MOWATO_AUFBEWAHRUNG_TAGE",
                           STANDARD_AUFBEWAHRUNG_TAGE, kleinster_wert=1)


def lade_konfiguration(umgebung):
    """Baut die Konfiguration des Servers aus den Umgebungsvariablen."""
    # umgebung ist im Betrieb os.environ, im Test ein normales dict.
    return Konfiguration(
        datenbank_url=lies_pflichtwert(umgebung, "MOWATO_DATENBANK_URL"),
        client_schluessel=lies_schluessel(umgebung,
                                          "MOWATO_CLIENT_SCHLUESSEL"),
        lese_schluessel=lies_schluessel(umgebung, "MOWATO_LESE_SCHLUESSEL"),
        host=umgebung.get("MOWATO_HOST", STANDARD_HOST),
        port=lies_ganze_zahl(umgebung, "MOWATO_PORT", STANDARD_PORT,
                             kleinster_wert=1),
    )
