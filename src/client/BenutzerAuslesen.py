"""Ueberwacht An- und Abmeldungen von Benutzern und schreibt sie ins Log."""

import argparse
import logging
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

import psutil

if __package__:
    from .pfade import logordner_standard
    from .windows_aufgabe import hintergrund_interpreter_ermitteln
else:
    from pfade import logordner_standard
    from windows_aufgabe import hintergrund_interpreter_ermitteln


def ermittle_pfade(logdatei=None):
    """Baut den Logpfad und den dazugehörigen PID-Pfad plattformunabhängig."""
    if logdatei:
        logdatei = Path(logdatei)
    else:
        logdatei = logordner_standard() / "benutzer.log"
    return logdatei, logdatei.parent / "benutzer-monitor.pid"


def pid_lesen(pid_datei):
    """Liest die Prozessnummer aus der PID-Datei oder liefert None."""
    try:
        with Path(pid_datei).open("r", encoding="utf-8") as datei:
            return int(datei.read().strip())
    except (OSError, ValueError):
        return None


def konfiguriere_logger(logdatei):
    """Konfiguriert den Benutzerlogger und legt bei Bedarf den Logordner an."""
    logdatei = Path(logdatei)
    logdatei.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("BenutzerAuslesen")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.handlers.clear()

    handler = logging.FileHandler(logdatei, mode="a", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s - %(message)s"))
    logger.addHandler(handler)
    return logger


def eingeloggte_nutzer_ermitteln(logger):
    """Schreibt die aktuell angemeldeten Benutzer ins Benutzerlog."""
    users = psutil.users()
    if users:
        for user in users:
            ergebnis = (
                f"Benutzer: {user.name}, "
                f"Terminal: {user.terminal}, "
                f"Host: {user.host}"
            )
            logger.info(ergebnis)
    else:
        logger.info("Keine eingeloggten Benutzer gefunden.")


def benutzer_anmeldungen_ueberwachen(pruefintervall=5, logdatei=None):
    """Überwacht An- und Abmeldungen und schreibt Änderungen ins Log."""
    logdatei, pid_datei = ermittle_pfade(logdatei)
    logger = konfiguriere_logger(logdatei)
    pid_datei.parent.mkdir(parents=True, exist_ok=True)

    bekannte_benutzer = set()
    erster_durchlauf = True
    logger.info("Benutzerüberwachung gestartet.")

    with pid_datei.open("w", encoding="utf-8") as datei:
        datei.write(str(os.getpid()))

    while True:
        users = psutil.users()
        aktuelle_benutzer = {
            (user.name, user.terminal, user.host)
            for user in users
        }

        neue_anmeldungen = aktuelle_benutzer - bekannte_benutzer
        abmeldungen = bekannte_benutzer - aktuelle_benutzer

        if erster_durchlauf or neue_anmeldungen or abmeldungen:
            eingeloggte_nutzer_ermitteln(logger)

            for name, terminal, host in sorted(neue_anmeldungen):
                if not erster_durchlauf:
                    ergebnis = (
                        f"Neue Anmeldung: Benutzer: {name}, "
                        f"Terminal: {terminal}, Host: {host}"
                    )
                    logger.info(ergebnis)

            for name, terminal, host in sorted(abmeldungen):
                ergebnis = (
                    f"Abmeldung: Benutzer: {name}, "
                    f"Terminal: {terminal}, Host: {host}"
                )
                logger.info(ergebnis)

        bekannte_benutzer = aktuelle_benutzer
        erster_durchlauf = False
        time.sleep(pruefintervall)


def ueberwachung_laeuft(pid_datei=None):
    """Prüft, ob der in der PID-Datei gespeicherte Prozess noch existiert."""
    if pid_datei is None:
        _, pid_datei = ermittle_pfade()

    pid = pid_lesen(pid_datei)
    if pid is None:
        return False
    return psutil.pid_exists(pid)


def ueberwachung_starten(logdatei=None):
    """Startet die Benutzerüberwachung im Hintergrund unter Windows oder Linux."""
    logdatei, pid_datei = ermittle_pfade(logdatei)
    pid_datei.parent.mkdir(parents=True, exist_ok=True)

    if ueberwachung_laeuft(pid_datei):
        print("Die Benutzerüberwachung läuft bereits.")
        return

    kommando = [
        sys.executable,
        os.path.abspath(__file__),
        "--monitor",
        "--logdatei",
        str(logdatei),
    ]

    if platform.system() == "Windows":
        kommando[0] = hintergrund_interpreter_ermitteln(sys.executable)
        subprocess.Popen(
            kommando,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
            | subprocess.DETACHED_PROCESS,
            close_fds=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        subprocess.Popen(
            kommando,
            start_new_session=True,
            close_fds=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    print(f"Benutzerüberwachung wurde im Hintergrund gestartet: {logdatei}")


def ueberwachung_stoppen(logdatei=None):
    """Beendet den Hintergrundprozess plattformunabhängig über psutil."""
    logdatei, pid_datei = ermittle_pfade(logdatei)
    pid = pid_lesen(pid_datei)
    if pid is None:
        print("Die Benutzerüberwachung läuft nicht.")
        return

    try:
        psutil.Process(pid).terminate()
    except psutil.NoSuchProcess:
        print("Der Überwachungsprozess war bereits beendet.")
    except psutil.AccessDenied:
        print(f"Keine Berechtigung, den Prozess {pid} zu beenden.")
        return

    konfiguriere_logger(logdatei).info("Benutzerüberwachung wurde beendet.")
    pid_datei.unlink(missing_ok=True)
    print("Benutzerüberwachung wurde beendet.")


def main(argumente=None):
    """Liest die Kommandozeilenparameter und startet oder stoppt die Überwachung."""
    parser = argparse.ArgumentParser(
        description="Überwacht Benutzeran- und Abmeldungen.")
    parser.add_argument("--start", action="store_true", help="Überwachung starten")
    parser.add_argument("--stop", action="store_true", help="Überwachung beenden")
    parser.add_argument("--monitor", action="store_true",
                        help="Überwachung im Vordergrund ausführen")
    parser.add_argument("--logdatei",
                        help="Pfad zur Logdatei (Standard: betriebssystemabhängig)")
    parser.add_argument("--pruefintervall", type=int, default=5,
                        help="Prüfintervall in Sekunden")
    parameter = parser.parse_args(argumente)

    if parameter.stop:
        ueberwachung_stoppen(parameter.logdatei)
    elif parameter.monitor:
        benutzer_anmeldungen_ueberwachen(
            parameter.pruefintervall, parameter.logdatei)
    else:
        ueberwachung_starten(parameter.logdatei)


if __name__ == "__main__":
    main()