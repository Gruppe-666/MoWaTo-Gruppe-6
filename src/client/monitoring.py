"""Modul monitoring: erfasst Messwerte und übergibt sie an das Alarmsystem."""

import argparse
import os
import sys
import time
from datetime import datetime
from pathlib import Path

if __package__:
    from . import sammler
    from .alarm import alarm_pruefen
    from .BenutzerAuslesen import eingeloggte_nutzer_ermitteln, konfiguriere_logger
    from .pfade import logordner_standard
else:
    import sammler
    from alarm import alarm_pruefen
    from BenutzerAuslesen import eingeloggte_nutzer_ermitteln, konfiguriere_logger
    from pfade import logordner_standard


def plattenplatz_ermitteln(pfad="C:/"):
    """Ermittelt und gibt den Speicherplatz des Dateisystems am Pfad aus."""
    speicher = sammler.plattenplatz_ermitteln(pfad)
    gib = 1024**3
    print(f"Gesamtspeicher: {speicher.total / gib:.2f} GiB")
    print(f"Belegter Speicher: {speicher.used / gib:.2f} GiB")
    print(f"Freier Speicher: {speicher.free / gib:.2f} GiB")
    print(f"Auslastung: {speicher.percent}%")
    return speicher


def prozessanzahl_ermitteln():
    """Ermittelt und gibt die Anzahl der laufenden Prozesse aus."""
    anzahl = sammler.prozessanzahl_ermitteln()
    print(f"Laufende Prozesse: {anzahl}")
    return anzahl


def messdaten_speichern(meldung, logdatei):
    """Haengt Messdaten mit Zeitstempel an die Logdatei an."""
    pfad = Path(logdatei)
    pfad.parent.mkdir(parents=True, exist_ok=True)
    zeitpunkt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with pfad.open("a", encoding="utf-8") as datei:
        datei.write(f"{zeitpunkt} | {meldung}\n")


def plattenplatz_pruefen(softlimit, hardlimit, pfad, *, messdaten_logdatei=None, **alarm_optionen):
    """Misst die Plattenbelegung in Prozent und übergibt sie an das Alarmsystem."""
    speicher = plattenplatz_ermitteln(pfad)
    if messdaten_logdatei is not None:
        gib = 1024**3
        messdaten_speichern(
            f"Festplatte ({pfad}): Gesamt={speicher.total / gib:.2f} GiB, "
            f"Belegt={speicher.used / gib:.2f} GiB, "
            f"Frei={speicher.free / gib:.2f} GiB, "
            f"Auslastung={speicher.percent}%",
            messdaten_logdatei
        )
    return alarm_pruefen(speicher.percent, softlimit, hardlimit,
                         f"Plattenplatz belegt in % ({pfad})", **alarm_optionen)


def prozesse_pruefen(softlimit, hardlimit, *, messdaten_logdatei=None, **alarm_optionen):
    """Misst die Prozessanzahl und übergibt sie an das Alarmsystem."""
    anzahl = prozessanzahl_ermitteln()
    if messdaten_logdatei is not None:
        messdaten_speichern(
            f"Laufende Prozesse: {anzahl}",
            messdaten_logdatei
        )
    return alarm_pruefen(anzahl, softlimit, hardlimit,
                         "Anzahl laufender Prozesse", **alarm_optionen)


def systemdaten_speichern(logdatei):
    """Holt CPU-, RAM- und Akkudaten vom Sammler und speichert sie im Log."""
    system = sammler.systemdaten_ermitteln()
    ram = system["ram"]
    akku = sammler.akku_ermitteln()

    daten = [
        (f"Betriebssystem: {system['betriebssystem']} "
         f"{system['betriebssystemversion']}"),
        f"Prozessor: {system['prozessor'] or 'unbekannt'}",
        f"Physische CPU-Kerne: {system['cpu_kerne_physisch']}",
        f"Logische CPU-Kerne: {system['cpu_kerne_logisch']}",
        f"CPU-Auslastung: {system['cpu_auslastung_prozent']}%",
        f"RAM Gesamt: {ram['gesamt_gib']:.2f} GiB",
        f"RAM Verfuegbar: {ram['verfuegbar_gib']:.2f} GiB",
        f"RAM Auslastung: {ram['auslastung_prozent']}%",
    ]

    if akku is not None:
        daten.append(f"Akkustand: {akku['ladestand_prozent']}%")
        daten.append(f"Netzteil angeschlossen: {akku['netzteil_angeschlossen']}")

    for meldung in daten:
        print(meldung)
        messdaten_speichern(meldung, logdatei)


def lese_parameter(argumente=None):
    """Definiert die Kommandozeilenparameter (Hilfe mit -h oder --help)."""
    parser = argparse.ArgumentParser(
        description="Überwacht Plattenplatz und Prozessanzahl. Bei Überschreitung "
                    "des Softlimits gibt es Warnung und Logeintrag, bei "
                    "Überschreitung des Hardlimits zusätzlich eine E-Mail.")
    parser.add_argument("--check", choices=["disk", "processes", "users", "system", "all"],
                        default="all", help="Was geprüft wird (Standard: all)")
    parser.add_argument("--pfad", default=os.path.abspath(os.sep),
                        help="Pfad des Dateisystems für den Plattenplatz")
    parser.add_argument("--disk-soft", type=float, default=80,
                        help="Softlimit Plattenbelegung in Prozent (Standard: 80)")
    parser.add_argument("--disk-hard", type=float, default=90,
                        help="Hardlimit Plattenbelegung in Prozent (Standard: 90)")
    parser.add_argument("--processes-soft", type=int, default=250,
                        help="Softlimit Prozessanzahl (Standard: 250)")
    parser.add_argument("--processes-hard", type=int, default=400,
                        help="Hardlimit Prozessanzahl (Standard: 400)")
    parser.add_argument("--messdaten-logdatei", default="messdaten.log",
                        help="Pfad der Messdaten-Logdatei")
    parser.add_argument("--logdatei", default="alarm.log",
                        help="Pfad der Logdatei (Standard: alarm.log)")
    parser.add_argument("--mail-empfaenger",
                        help="E-Mail-Empfänger; ohne Angabe wird keine Mail gesendet")
    parser.add_argument("--mail-absender", default="monitoring@localhost",
                        help="E-Mail-Absender")
    parser.add_argument("--mail-server", default="localhost", help="SMTP-Server")
    parser.add_argument("--mail-port", type=int, default=25, help="SMTP-Port")
    parser.add_argument("--kein-tls", action="store_true",
                        help="STARTTLS abschalten (z. B. für lokalen Testserver)")
    parser.add_argument("--intervall", type=int,
                        help="Messintervall in Sekunden")
    parser.add_argument("--durchlaeufe", type=int,
                        help="Anzahl der Messdurchlaeufe")
    parser.add_argument("--nutzer-logordner",
                        help="Ordner fuer benutzer.log (Standard: Logordner "
                             "im Benutzerprofil, siehe pfade.py)")

    parameter = parser.parse_args(argumente)

    if parameter.intervall is not None and parameter.intervall < 1:
        parser.error("Das Intervall muss positiv sein.")

    if parameter.durchlaeufe is not None:
        if parameter.durchlaeufe < 1:
            parser.error("Mindestens ein Durchlauf erforderlich.")
        if parameter.durchlaeufe > 1 and parameter.intervall is None:
            parser.error("Mehrere Durchlaeufe benoetigen ein Intervall.")

    return parameter


def baue_mail_einstellungen(parameter):
    """Erstellt die Mail-Einstellungen oder None, wenn kein Empfänger gesetzt ist."""
    if not parameter.mail_empfaenger:
        return None
    return {
        "server": parameter.mail_server,
        "port": parameter.mail_port,
        "tls": not parameter.kein_tls,
        "absender": parameter.mail_absender,
        "empfaenger": parameter.mail_empfaenger,
    }


def pruefungen_ausfuehren(parameter, nutzer_logger=None):
    """Fuehrt alle ausgewaehlten Monitoring-Pruefungen aus."""
    optionen = {
        "logdatei": parameter.logdatei,
        "messdaten_logdatei": parameter.messdaten_logdatei,
        "mail_einstellungen": baue_mail_einstellungen(parameter),
    }

    if parameter.check in ("disk", "all"):
        plattenplatz_pruefen(
            parameter.disk_soft,
            parameter.disk_hard,
            parameter.pfad,
            **optionen
        )

    if parameter.check in ("processes", "all"):
        prozesse_pruefen(
            parameter.processes_soft,
            parameter.processes_hard,
            **optionen
        )

    if parameter.check in ("users", "all"):
        eingeloggte_nutzer_ermitteln(nutzer_logger)

    if parameter.check in ("system", "all"):
        systemdaten_speichern(parameter.messdaten_logdatei)


def main(argumente=None):
    """Startet einmalige oder regelmaessige Messungen."""
    parameter = lese_parameter(argumente)

    nutzer_logger = None
    if parameter.check in ("users", "all"):
        nutzer_logordner = parameter.nutzer_logordner or logordner_standard()
        nutzer_logger = konfiguriere_logger(
            Path(nutzer_logordner) / "benutzer.log")

    durchlauf = 0

    try:
        while True:
            durchlauf += 1
            try:
                pruefungen_ausfuehren(parameter, nutzer_logger)
            except OSError as fehler:
                # Ein einzelner Lauf soll den Fehler melden (Exit-Code fuer
                # den Aufgabenplaner); im Dauerbetrieb geht es weiter.
                if parameter.intervall is None:
                    raise
                print(f"Fehler in Messdurchlauf {durchlauf}: {fehler}",
                      file=sys.stderr)
            else:
                print(f"Messdurchlauf {durchlauf} abgeschlossen.")

            if parameter.intervall is None:
                break

            if (parameter.durchlaeufe is not None
                    and durchlauf >= parameter.durchlaeufe):
                break

            time.sleep(parameter.intervall)

    except KeyboardInterrupt:
        print("Monitoring beendet.")


if __name__ == "__main__":
    main()
