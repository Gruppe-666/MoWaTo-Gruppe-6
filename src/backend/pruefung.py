"""Modul pruefung: prüft, ob eine Messung vom Client gültig ist.

Das Backend nimmt nur Messungen an, die hier keinen Fehler ergeben. Welche
Felder es gibt und welche Regeln gelten, steht in docs/API.md#eine-messung.
"""

from datetime import datetime

# Felder mit Text, die in jeder Messung vorkommen und nicht leer sein dürfen.
TEXTFELDER = ["client_id", "rechnername", "betriebssystem"]

# Felder mit Prozentwerten: eine Zahl von 0 bis 100.
PROZENTFELDER = ["festplatte_prozent", "cpu_prozent", "ram_prozent"]

# Längere Texte lehnen wir ab, damit niemand die Datenbank mit Unsinn füllt.
MAX_TEXTLAENGE = 200


def ist_zahl(wert):
    """Gibt True zurück, wenn der Wert eine Zahl ist (int oder float)."""
    # Vorsicht: In Python ist True eine Zahl (True == 1). Ein Client, der
    # "cpu_prozent": true schickt, hat aber einen Fehler. Darum extra prüfen.
    if isinstance(wert, bool):
        return False
    return isinstance(wert, (int, float))


def pruefe_textfeld(daten, feld):
    """Prüft ein Textfeld und gibt eine Fehlermeldung oder None zurück."""
    wert = daten.get(feld)
    if not isinstance(wert, str) or wert.strip() == "":
        return f"{feld} fehlt oder ist leer."
    if len(wert) > MAX_TEXTLAENGE:
        return f"{feld} ist länger als {MAX_TEXTLAENGE} Zeichen."
    return None


def pruefe_zeitpunkt(daten):
    """Prüft den Zeitpunkt und gibt eine Fehlermeldung oder None zurück."""
    if "zeitpunkt" not in daten:
        return "zeitpunkt fehlt."
    wert = daten["zeitpunkt"]
    if not isinstance(wert, str):
        return "zeitpunkt muss ein Text sein, z. B. 2026-12-10T09:00:00."
    try:
        zeitpunkt = datetime.fromisoformat(wert)
    except ValueError:
        return f"zeitpunkt '{wert}' ist kein gültiges Datum im ISO-Format."
    # Das Frontend rechnet zurzeit mit Zeiten ohne Zeitzone. Gemischte Werte
    # ließen sich nicht vergleichen. Siehe docs/Offene-Fragen-Client.md, 6.
    if zeitpunkt.tzinfo is not None:
        return "zeitpunkt darf (noch) keine Zeitzone enthalten."
    return None


def pruefe_prozentfeld(daten, feld):
    """Prüft einen Prozentwert und gibt eine Fehlermeldung oder None zurück."""
    wert = daten.get(feld)
    if not ist_zahl(wert) or not 0 <= wert <= 100:
        return f"{feld} muss eine Zahl von 0 bis 100 sein."
    return None


def pruefe_prozessanzahl(daten):
    """Prüft die Prozessanzahl und gibt eine Fehlermeldung oder None zurück."""
    wert = daten.get("prozessanzahl")
    if isinstance(wert, bool) or not isinstance(wert, int) or wert < 0:
        return "prozessanzahl muss eine ganze Zahl ab 0 sein."
    return None


def pruefe_temperatur(daten):
    """Prüft die Temperatur und gibt eine Fehlermeldung oder None zurück."""
    # Die Temperatur ist Pflicht, darf aber null sein: Unter Windows ist sie
    # ohne Adminrechte nicht lesbar (siehe docs/Offene-Fragen-Client.md, 3).
    if "temperatur_grad" not in daten:
        return "temperatur_grad fehlt (null ist erlaubt)."
    wert = daten["temperatur_grad"]
    if wert is not None and not ist_zahl(wert):
        return "temperatur_grad muss eine Zahl oder null sein."
    return None


def pruefe_messung(daten):
    """Prüft eine Messung und gibt die Liste der Fehler zurück (leer = gültig)."""
    if not isinstance(daten, dict):
        return ["Die Messung muss ein JSON-Objekt sein."]

    # Jede Prüfung gibt eine Meldung oder None zurück. Wir sammeln alle
    # Meldungen, statt beim ersten Fehler aufzuhören. So sieht der Client
    # auf einen Blick alles, was er reparieren muss.
    ergebnisse = []
    for feld in TEXTFELDER:
        ergebnisse.append(pruefe_textfeld(daten, feld))
    ergebnisse.append(pruefe_zeitpunkt(daten))
    for feld in PROZENTFELDER:
        ergebnisse.append(pruefe_prozentfeld(daten, feld))
    ergebnisse.append(pruefe_prozessanzahl(daten))
    ergebnisse.append(pruefe_temperatur(daten))

    return [meldung for meldung in ergebnisse if meldung is not None]
