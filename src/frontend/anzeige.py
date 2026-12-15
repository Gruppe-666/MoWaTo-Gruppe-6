"""Modul anzeige: bereitet Clients und Messungen für die Seiten auf.

Hier wird gerechnet und formatiert: Texte mit deutschem Komma, Stufen,
Balken, Problemliste, Daten für die Diagramme. Die HTML-Vorlagen zeigen die
fertigen Werte nur noch an. Weil dieses Modul Flask nicht kennt, lässt es
sich ohne Browser und ohne Server mit pytest prüfen.

app.py holt die Daten von der Datenquelle und ruft die Funktionen hier auf.
"""

import math
from datetime import datetime, timedelta
from urllib.parse import quote

from src.client.alarm import HARD, OK, SOFT
from src.frontend.status import (
    GRENZWERTE,
    KEINE_DATEN,
    OFFLINE,
    anzeige_stufe,
    probleme_der_messung,
    status_der_messung,
    status_des_clients,
)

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

# Bei welchen Stufen der Browser einen Alarmton spielt. Soft bewusst nicht:
# Warnungen gibt es oft, ein Ton bei jeder würde schnell nur noch nerven.
# Das passt zu alarm.py, wo auch nur hard eine E-Mail auslöst.
TON_BEI = [HARD, OFFLINE]

# Wie oft der Browser nach neuen Alarmen fragt. Die Mess-Aufgabe des Clients
# läuft jede Minute, öfter als alle paar Sekunden zu fragen bringt nichts.
ABFRAGE_SEKUNDEN = 10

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
    # quote() macht Sonderzeichen in der ID adressentauglich, z. B. wird aus
    # einem Leerzeichen "%20". Die Route in app.py nimmt <path:...>, damit
    # auch eine ID mit "/" funktioniert.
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
        # Je Problem: Stufe, was betroffen ist (Messwert oder "offline")
        # und der Text für die Seite.
        texte = []
        if stufe == OFFLINE:
            # Nur "offline" melden, nicht die alten Grenzwerte: Die sind
            # veraltet und würden die Liste mit Fehlalarmen füllen.
            zeitpunkt = datetime.fromisoformat(letzte_messung["zeitpunkt"])
            dauer = formatiere_dauer(zeitpunkt, jetzt)
            texte.append((OFFLINE, OFFLINE, "offline seit " + dauer))
        elif stufe in (SOFT, HARD):
            for problem in probleme_der_messung(letzte_messung):
                texte.append((problem["stufe"], problem["messwert"],
                              text_fuer_problem(problem)))
        # Bei ok und keine Daten bleibt texte leer: kein Problem.
        for problem_stufe, betroffen, text in texte:
            probleme.append({
                "schluessel": problem_schluessel(client, betroffen,
                                                 problem_stufe),
                "rechnername": client["rechnername"],
                "detail_url": detail_url(client),
                "stufe": problem_stufe,
                "symbol": DARSTELLUNG[problem_stufe]["symbol"],
                "klasse": DARSTELLUNG[problem_stufe]["klasse"],
                "text": text,
            })
    return sorted(probleme, key=sortierschluessel)


def problem_schluessel(client, betroffen, stufe):
    """Gibt eine feste Kennung für ein Problem zurück, z. B. 'pc-1|ram_prozent|hard'."""
    # Der Text eines Problems enthält den Messwert und ändert sich darum bei
    # jeder Messung. Der Schlüssel bleibt gleich, solange es dasselbe Problem
    # ist. Daran erkennt alarm.js im Browser, ob ein Problem neu ist.
    return f"{client['id']}|{betroffen}|{stufe}"


# --- Alarmton im Browser ---

def alarm_meldungen(probleme):
    """Wählt aus den aktuellen Problemen die aus, die einen Ton auslösen."""
    # Hier in Python statt in alarm.js entschieden, damit es pytest prüfen
    # kann. Das JavaScript vergleicht nur noch: Ist ein Schlüssel neu?
    meldungen = []
    for problem in probleme:
        if problem["stufe"] in TON_BEI:
            meldungen.append({
                "schluessel": problem["schluessel"],
                "rechnername": problem["rechnername"],
                "stufe": problem["stufe"],
                "text": problem["text"],
            })
    return meldungen


def baue_testalarm(nummer):
    """Baut einen erfundenen Alarm zum Vorführen des Alarmtons."""
    # Die Nummer steckt im Schlüssel. So ist jeder Testalarm neu und es
    # piept bei jedem Klick, nicht nur beim ersten.
    return {
        "schluessel": f"demo-pc|testalarm|{nummer}",
        "rechnername": "demo-pc",
        "stufe": HARD,
        "text": f"Testalarm Nr. {nummer} (nur zur Vorführung)",
    }


# --- Detailseite eines Clients ---

# Zeiträume, die man auf der Detailseite wählen kann: Kürzel in der Adresse
# (?zeitraum=24h), Text auf dem Knopf und Länge.
ZEITRAEUME = {
    "1h": {"text": "1 Stunde", "dauer": timedelta(hours=1)},
    "24h": {"text": "24 Stunden", "dauer": timedelta(hours=24)},
    "7d": {"text": "7 Tage", "dauer": timedelta(days=7)},
    "30d": {"text": "30 Tage", "dauer": timedelta(days=30)},
}
STANDARD_ZEITRAUM = "24h"

# Höchstens so viele Punkte je Diagramm. Misst ein Client jede Minute, hat er
# nach 30 Tagen über 40 000 Messungen. So viele Punkte kann niemand
# unterscheiden, sie machen die Seite aber langsam.
HOECHSTENS_PUNKTE = 360

# So viele Messungen stehen unter den Diagrammen in der Tabelle.
TABELLE_ZEILEN = 20


def waehle_zeitraum(kuerzel):
    """Gibt das Kürzel zurück, wenn es ein bekannter Zeitraum ist, sonst den Standard."""
    # Die Adresse kann jeder verändern (?zeitraum=quatsch). Statt eines
    # Fehlers zeigen wir dann einfach den Standard.
    if kuerzel in ZEITRAEUME:
        return kuerzel
    return STANDARD_ZEITRAUM


def messungen_im_zeitraum(verlauf, jetzt, dauer):
    """Gibt nur die Messungen zurück, die höchstens dauer alt sind."""
    grenze = jetzt - dauer
    ergebnis = []
    for messung in verlauf:
        if datetime.fromisoformat(messung["zeitpunkt"]) >= grenze:
            ergebnis.append(messung)
    return ergebnis


def ausduennen(messungen, hoechstens=HOECHSTENS_PUNKTE):
    """Gibt höchstens 'hoechstens' Messungen zurück, gleichmäßig verteilt."""
    if len(messungen) <= hoechstens:
        return list(messungen)
    # Jede schritt-te Messung nehmen. math.ceil rundet auf, damit es sicher
    # nicht mehr als hoechstens werden. Bei 1000 Messungen und 360 Punkten
    # ist schritt = 3, also jede dritte Messung.
    schritt = math.ceil(len(messungen) / hoechstens)
    # [::schritt] ist "Slicing": vom Anfang bis zum Ende in Schritten.
    ausgewaehlt = messungen[::schritt]
    # Die neueste Messung soll immer dabei sein, sonst endet das Diagramm
    # vor dem aktuellen Wert.
    if ausgewaehlt[-1] is not messungen[-1]:
        if len(ausgewaehlt) == hoechstens:
            ausgewaehlt[-1] = messungen[-1]
        else:
            ausgewaehlt.append(messungen[-1])
    return ausgewaehlt


def baue_diagramme(messungen, grenzwerte=GRENZWERTE):
    """Bereitet die Messungen als Daten für die Diagramme (Chart.js) auf."""
    # Das Ergebnis geht als JSON an static/verlauf.js. Dort wird nur noch
    # gezeichnet. Fehlende Werte bleiben None (in JSON: null). Chart.js
    # lässt an diesen Stellen eine Lücke, statt eine 0 zu zeichnen.
    zeitpunkte = []
    for messung in messungen:
        zeitpunkt = datetime.fromisoformat(messung["zeitpunkt"])
        zeitpunkte.append(zeitpunkt.strftime("%d.%m. %H:%M"))
    reihen = []
    for messwert, anzeige in ANZEIGE.items():
        werte = [messung.get(messwert) for messung in messungen]
        limits = grenzwerte.get(messwert, {})
        reihen.append({
            "schluessel": messwert,
            "name": anzeige["name"],
            "einheit": anzeige["einheit"],
            "werte": werte,
            "softlimit": limits.get("softlimit"),
            "hardlimit": limits.get("hardlimit"),
            # Ohne einen einzigen Wert (z. B. Temperatur unter Windows)
            # zeigt die Seite einen Hinweis statt eines leeren Diagramms.
            "hat_werte": any(wert is not None for wert in werte),
        })
    return {"zeitpunkte": zeitpunkte, "reihen": reihen}


def baue_tabellenzeilen(messungen, anzahl=TABELLE_ZEILEN):
    """Gibt die neuesten Messungen als Tabellenzeilen zurück, die neueste zuerst."""
    zeilen = []
    # reversed(): von hinten nach vorne, also die neueste zuerst.
    for messung in list(reversed(messungen))[:anzahl]:
        stufen = status_der_messung(messung)
        zellen = []
        for messwert in ANZEIGE:
            zellen.append(baue_zelle(messwert, messung, stufen))
        zeilen.append({
            "zeitpunkt": formatiere_zeitpunkt(messung),
            "zellen": zellen,
        })
    return zeilen


def baue_zeitraum_auswahl(aktiv):
    """Gibt die Knöpfe für die Zeitraum-Auswahl zurück, der aktive markiert."""
    auswahl = []
    for kuerzel, zeitraum in ZEITRAEUME.items():
        auswahl.append({
            "kuerzel": kuerzel,
            "text": zeitraum["text"],
            "aktiv": kuerzel == aktiv,
        })
    return auswahl


def baue_detail(client, verlauf, jetzt, zeitraum=STANDARD_ZEITRAUM):
    """Bereitet alles für die Detailseite eines Clients auf."""
    zeitraum = waehle_zeitraum(zeitraum)
    # Die Kopfzeile sieht aus wie die Zeile des Clients in der Übersicht.
    # So erkennt man den Client sofort wieder.
    kopf = baue_uebersicht([client], jetzt)[0]
    im_zeitraum = messungen_im_zeitraum(verlauf, jetzt,
                                        ZEITRAEUME[zeitraum]["dauer"])
    return {
        "kopf": kopf,
        "probleme": aktuelle_probleme([client], jetzt),
        "zeitraum": zeitraum,
        "zeitraum_text": ZEITRAEUME[zeitraum]["text"],
        "zeitraum_auswahl": baue_zeitraum_auswahl(zeitraum),
        "anzahl_messungen": len(im_zeitraum),
        "diagramme": baue_diagramme(ausduennen(im_zeitraum)),
        "tabelle": baue_tabellenzeilen(im_zeitraum),
    }


def finde_client(clients, client_id):
    """Gibt den Client mit dieser ID zurück, sonst None."""
    for client in clients:
        if client["id"] == client_id:
            return client
    return None
