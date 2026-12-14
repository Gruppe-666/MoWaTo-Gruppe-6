"""Modul app: die Web-Anwendung des Frontends (Flask).

Dieses Modul verbindet Datenquelle, Status-Logik und HTML-Vorlagen. Es holt
die Daten nie selbst, sondern fragt immer die Datenquelle. Alles, was
gerechnet oder formatiert wird, passiert hier in Python. Die Vorlage zeigt
die fertigen Texte nur an. Siehe docs/Frontend-Plan.md.

Starten (aus dem Hauptverzeichnis des Repositorys):

    python -m src.frontend.app

Danach im Browser http://127.0.0.1:5000 öffnen.
"""

import os
from datetime import datetime
from urllib.parse import quote

from flask import Flask, render_template

from src.client.alarm import HARD, OK, SOFT
from src.frontend.datenquelle import MockDatenquelle
from src.frontend.status import (
    GRENZWERTE,
    KEINE_DATEN,
    OFFLINE,
    OFFLINE_NACH,
    anzeige_stufe,
    probleme_der_messung,
    status_der_messung,
    status_des_clients,
)

# Die Mock-Daten haben feste Zeitpunkte (10.12.2026, neueste um 09:00 Uhr).
# Würde die Seite mit der echten Uhrzeit rechnen, wären alle Clients
# "offline". Darum rechnet sie im Mock-Betrieb mit dieser festen Zeit.
MOCK_JETZT = datetime(2026, 12, 10, 9, 5, 0)

NICHT_VERFUEGBAR = "nicht verfügbar"

# Wie jede Stufe auf der Seite aussieht. Die Klasse wählt in
# static/stil.css die Farbe. Das Symbol steht zusätzlich da, damit man die
# Stufe auch ohne Farben erkennt, z. B. bei einer Farbsehschwäche.
DARSTELLUNG = {
    OK: {"symbol": "✔", "klasse": "stufe-ok"},
    SOFT: {"symbol": "⚠", "klasse": "stufe-soft"},
    HARD: {"symbol": "✖", "klasse": "stufe-hard"},
    OFFLINE: {"symbol": "⊘", "klasse": "stufe-offline"},
    KEINE_DATEN: {"symbol": "?", "klasse": "stufe-keine-daten"},
}

# Reihenfolge in Tabelle und Problemliste: Probleme zuerst.
REIHENFOLGE = [HARD, SOFT, OFFLINE, KEINE_DATEN, OK]

# Anzeigename und Einheit je Messwert. Die Reihenfolge hier ist die
# Reihenfolge der Spalten. Grenzwerte stehen bewusst NICHT hier, sondern nur
# in GRENZWERTE in status.py, damit es sie nur an einer Stelle gibt.
ANZEIGE = {
    "cpu_prozent": {"name": "CPU", "einheit": "%"},
    "ram_prozent": {"name": "RAM", "einheit": "%"},
    "festplatte_prozent": {"name": "Festplatte", "einheit": "%"},
    "prozessanzahl": {"name": "Prozesse", "einheit": ""},
    "temperatur_grad": {"name": "Temperatur", "einheit": "°C"},
}


def mock_uhr():
    """Gibt immer dieselbe Zeit zurück, passend zu den Mock-Daten."""
    return MOCK_JETZT


def datenquelle_aus_umgebung():
    """Wählt die Datenquelle anhand der Umgebungsvariable MOWATO_DATENQUELLE."""
    art = os.environ.get("MOWATO_DATENQUELLE", "mock")
    if art == "mock":
        return MockDatenquelle()
    # "api" kommt erst, wenn es das Backend gibt (Schritt 7 im Frontend-Plan).
    raise ValueError(
        f"Unbekannte Datenquelle '{art}'. Zurzeit gibt es nur 'mock'.")


def uhr_fuer(datenquelle):
    """Gibt die passende Uhr zurück: feste Zeit für Mock-Daten, sonst die echte."""
    if isinstance(datenquelle, MockDatenquelle):
        return mock_uhr
    # Achtung: datetime.now ohne Klammern. Wir geben die Funktion selbst
    # zurück, nicht die Uhrzeit von jetzt. Aufgerufen wird sie erst später.
    return datetime.now


# --- Werte und Zeiten als Text ---

def formatiere_zeitpunkt(messung):
    """Gibt den Zeitpunkt einer Messung lesbar zurück, ohne Messung 'keine Daten'."""
    if messung is None:
        return KEINE_DATEN
    zeitpunkt = datetime.fromisoformat(messung["zeitpunkt"])
    return zeitpunkt.strftime("%d.%m.%Y %H:%M")


def formatiere_wert(wert, einheit):
    """Gibt einen Messwert mit deutschem Komma und Einheit zurück, z. B. '95,5 %'."""
    if wert is None:
        return NICHT_VERFUEGBAR
    if isinstance(wert, int):
        # Ganze Zahlen (Prozessanzahl, Grenzwerte) ohne Nachkommastelle.
        text = str(wert)
    else:
        text = f"{wert:.1f}".replace(".", ",")
    if einheit:
        text = text + " " + einheit
    return text


def formatiere_dauer(von, bis):
    """Gibt die Zeit zwischen zwei Zeitpunkten grob zurück, z. B. '6 Std.'."""
    minuten = int((bis - von).total_seconds() // 60)
    if minuten < 1:
        return "weniger als 1 Min."
    if minuten < 60:
        return f"{minuten} Min."
    stunden = minuten // 60
    if stunden < 24:
        return f"{stunden} Std."
    tage = stunden // 24
    if tage == 1:
        return "1 Tag"
    # "Tagen" passt zu "vor 2 Tagen" und zu "seit 2 Tagen".
    return f"{tage} Tagen"


def formatiere_alter(zeitpunkt, jetzt):
    """Gibt zurück, wie lange ein Zeitpunkt her ist, z. B. 'vor 5 Min.'."""
    # Liegt der Zeitpunkt in der Zukunft (falsch gestellte Uhr am Client),
    # ist die Sekundenzahl negativ. Auch das zählt hier als "gerade eben".
    if (jetzt - zeitpunkt).total_seconds() < 60:
        return "gerade eben"
    return "vor " + formatiere_dauer(zeitpunkt, jetzt)


# --- Tabellenzellen ---

def balken_breite(messwert, wert, grenzwerte=GRENZWERTE):
    """Gibt die Breite des Balkens in Prozent zurück, ohne Balken None."""
    if wert is None:
        return None
    if ANZEIGE[messwert]["einheit"] == "%":
        breite = wert
    elif messwert in grenzwerte:
        # Keine Prozentangabe (z. B. Prozessanzahl): Der Balken ist voll,
        # wenn das Hardlimit erreicht ist.
        breite = wert / grenzwerte[messwert]["hardlimit"] * 100
    else:
        # Ohne Grenzwerte (z. B. Temperatur) gibt es keinen Maßstab.
        return None
    return round(min(max(breite, 0), 100))


def baue_zelle(messwert, messung, stufen):
    """Bereitet einen Messwert als Tabellenzelle auf: Text, Stufe und Balken."""
    if messung is None:
        wert = None
    else:
        wert = messung.get(messwert)
    stufe = stufen.get(messwert)
    if stufe is None:
        # Wert fehlt oder wird nicht bewertet (Temperatur).
        klasse = "wert-unbewertet"
    else:
        klasse = "wert-" + stufe
    if stufe in (SOFT, HARD):
        symbol = DARSTELLUNG[stufe]["symbol"]
    else:
        symbol = ""
    return {
        "text": formatiere_wert(wert, ANZEIGE[messwert]["einheit"]),
        "fehlt": wert is None,
        "klasse": klasse,
        "symbol": symbol,
        "balken": balken_breite(messwert, wert),
    }


def grund_des_status(stufen, stufe):
    """Gibt die Namen der Messwerte zurück, die diese Stufe haben, z. B. 'Festplatte'."""
    namen = []
    for messwert, stufe_des_werts in stufen.items():
        if stufe_des_werts == stufe:
            namen.append(ANZEIGE[messwert]["name"])
    return ", ".join(namen)


def status_text(stufe, letzte_messung, stufen):
    """Gibt den Text für die Statusspalte zurück, z. B. 'hard: Festplatte'."""
    if stufe in (SOFT, HARD):
        return f"{stufe}: {grund_des_status(stufen, stufe)}"
    if stufe == OFFLINE:
        return f"offline (zuletzt: {status_des_clients(letzte_messung)})"
    return stufe


def detail_url(client):
    """Gibt die Adresse der Detailseite eines Clients zurück."""
    # quote() macht Sonderzeichen in der ID adressentauglich. Die Seite selbst
    # kommt erst in Schritt 5. Bis dahin führt der Link zu "nicht gefunden".
    return "/clients/" + quote(client["id"])


def sortierschluessel(eintrag):
    """Sortiert nach Stufe (Probleme zuerst), dann nach Rechnername."""
    return (REIHENFOLGE.index(eintrag["stufe"]), eintrag["rechnername"])


def baue_uebersicht(clients, jetzt):
    """Bereitet die Clients als Zeilen für die Übersichtstabelle auf."""
    # Hier wird gerechnet, in der HTML-Vorlage nur noch angezeigt. So lässt
    # sich diese Funktion ohne Browser und ohne Flask testen.
    zeilen = []
    for client in clients:
        letzte_messung = client["letzte_messung"]
        stufe = anzeige_stufe(letzte_messung, jetzt)
        if letzte_messung is None:
            stufen = {}
            letzte_meldung = "noch nie"
        else:
            stufen = status_der_messung(letzte_messung)
            zeitpunkt = datetime.fromisoformat(letzte_messung["zeitpunkt"])
            letzte_meldung = formatiere_alter(zeitpunkt, jetzt)
        zellen = []
        for messwert in ANZEIGE:
            zellen.append(baue_zelle(messwert, letzte_messung, stufen))
        zeilen.append({
            "rechnername": client["rechnername"],
            "betriebssystem": client["betriebssystem"],
            "detail_url": detail_url(client),
            "stufe": stufe,
            "status_text": status_text(stufe, letzte_messung, stufen),
            "status_symbol": DARSTELLUNG[stufe]["symbol"],
            "status_klasse": DARSTELLUNG[stufe]["klasse"],
            "letzte_meldung": letzte_meldung,
            "letzte_meldung_genau": formatiere_zeitpunkt(letzte_messung),
            "zellen": zellen,
        })
    return sorted(zeilen, key=sortierschluessel)


# --- Bereich "Auf einen Blick" ---

def zusammenfassung(zeilen):
    """Zählt, wie viele Clients es insgesamt und je Stufe gibt."""
    anzahl = {"gesamt": len(zeilen)}
    for stufe in REIHENFOLGE:
        anzahl[stufe] = 0
    for zeile in zeilen:
        anzahl[zeile["stufe"]] += 1
    return anzahl


def baue_kacheln(anzahl):
    """Bereitet die Zahlen aus zusammenfassung() als Kacheln auf."""
    kacheln = [{"titel": "gesamt", "anzahl": anzahl["gesamt"],
                "symbol": "", "klasse": "stufe-gesamt"}]
    for stufe in [OK, SOFT, HARD, OFFLINE, KEINE_DATEN]:
        kacheln.append({
            "titel": stufe,
            "anzahl": anzahl[stufe],
            "symbol": DARSTELLUNG[stufe]["symbol"],
            "klasse": DARSTELLUNG[stufe]["klasse"],
        })
    return kacheln


# --- Liste "Aktuelle Probleme" ---

def text_fuer_problem(problem):
    """Beschreibt ein Problem, z. B. 'Festplatte 95,5 % (Hardlimit 90 %)'."""
    anzeige = ANZEIGE[problem["messwert"]]
    if problem["stufe"] == HARD:
        limitname = "Hardlimit"
    else:
        limitname = "Softlimit"
    wert = formatiere_wert(problem["wert"], anzeige["einheit"])
    limit = formatiere_wert(problem["limit"], anzeige["einheit"])
    return f"{anzeige['name']} {wert} ({limitname} {limit})"


def aktuelle_probleme(clients, jetzt):
    """Gibt alle überschrittenen Grenzwerte und Offline-Clients sortiert zurück."""
    probleme = []
    for client in clients:
        letzte_messung = client["letzte_messung"]
        stufe = anzeige_stufe(letzte_messung, jetzt)
        texte = []
        if stufe == OFFLINE:
            # Nur "offline" melden, nicht die alten Grenzwerte: Die sind
            # veraltet und würden die Liste mit Fehlalarmen füllen.
            zeitpunkt = datetime.fromisoformat(letzte_messung["zeitpunkt"])
            dauer = formatiere_dauer(zeitpunkt, jetzt)
            texte.append((OFFLINE, "offline seit " + dauer))
        elif stufe in (SOFT, HARD):
            for problem in probleme_der_messung(letzte_messung):
                texte.append((problem["stufe"], text_fuer_problem(problem)))
        # Bei ok und keine Daten bleibt texte leer: kein Problem.
        for problem_stufe, text in texte:
            probleme.append({
                "rechnername": client["rechnername"],
                "detail_url": detail_url(client),
                "stufe": problem_stufe,
                "symbol": DARSTELLUNG[problem_stufe]["symbol"],
                "klasse": DARSTELLUNG[problem_stufe]["klasse"],
                "text": text,
            })
    return sorted(probleme, key=sortierschluessel)


# --- Flask ---

def erstelle_app(datenquelle=None, uhr=None):
    """Baut die Flask-Anwendung mit Datenquelle und Uhr und gibt sie zurück."""
    # Datenquelle und Uhr kommen von außen, wie mail_sender in alarm.py.
    # Tests geben eigene Mock-Daten und eine feste Uhr hinein.
    if datenquelle is None:
        datenquelle = datenquelle_aus_umgebung()
    if uhr is None:
        uhr = uhr_fuer(datenquelle)

    app = Flask(__name__)

    # @app.route("/") verbindet die Adresse "/" (Startseite) mit der Funktion
    # darunter. Ruft jemand die Seite auf, führt Flask sie aus und schickt
    # das Ergebnis als HTML an den Browser.
    @app.route("/")
    def uebersicht():
        """Zeigt Zusammenfassung, aktuelle Probleme und alle Clients."""
        jetzt = uhr()
        clients = datenquelle.hole_clients()
        zeilen = baue_uebersicht(clients, jetzt)
        spalten = []
        for anzeige in ANZEIGE.values():
            spalten.append(anzeige["name"])
        return render_template(
            "uebersicht.html",
            stand=jetzt.strftime("%d.%m.%Y %H:%M"),
            kacheln=baue_kacheln(zusammenfassung(zeilen)),
            probleme=aktuelle_probleme(clients, jetzt),
            spalten=spalten,
            zeilen=zeilen,
            darstellung=DARSTELLUNG,
            offline_minuten=int(OFFLINE_NACH.total_seconds() // 60),
        )

    return app


if __name__ == "__main__":
    erstelle_app().run()
