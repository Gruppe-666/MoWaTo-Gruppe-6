"""Modul monitoring: erfasst Messwerte und übergibt sie an das Alarmsystem."""

import argparse
import os
from datetime import datetime
from pathlib import Path

if __package__:
    from .alarm import alarm_pruefen
    from . import sammler
else:
    from alarm import alarm_pruefen
    import sammler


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


def lese_parameter(argumente=None):
    """Definiert die Kommandozeilenparameter (Hilfe mit -h oder --help)."""
    parser = argparse.ArgumentParser(
        description="Überwacht Plattenplatz und Prozessanzahl. Bei Überschreitung "
                    "des Softlimits gibt es Warnung und Logeintrag, bei "
                    "Überschreitung des Hardlimits zusätzlich eine E-Mail.")
    parser.add_argument("--check", choices=["disk", "processes", "all"],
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
    return parser.parse_args(argumente)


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


def main(argumente=None):
    """Führt die per Parameter gewählten Prüfungen aus."""
    parameter = lese_parameter(argumente)
    optionen = {
        "logdatei": parameter.logdatei,
        "messdaten_logdatei": parameter.messdaten_logdatei,
        "mail_einstellungen": baue_mail_einstellungen(parameter),
    }
    if parameter.check in ("disk", "all"):
        plattenplatz_pruefen(parameter.disk_soft, parameter.disk_hard,
                             parameter.pfad, **optionen)
    if parameter.check in ("processes", "all"):
        prozesse_pruefen(parameter.processes_soft, parameter.processes_hard,
                         **optionen)


if __name__ == "__main__":
    main()
