import psutil
import logging
import os
import sys
import subprocess
import time
import argparse
from pathlib import Path

# Standardpfade
log_ordner = Path("logs")
log_datei = log_ordner / "benutzer.log"
pid_datei = log_ordner / "benutzer-monitor.pid"


def logpfad_konfigurieren(ordner):
    """Konfiguriert den Speicherort der Log- und PID-Datei."""
    global log_ordner, log_datei, pid_datei

    log_ordner = Path(ordner).expanduser().resolve()
    log_ordner.mkdir(parents=True, exist_ok=True)

    log_datei = log_ordner / "benutzer.log"
    pid_datei = log_ordner / "benutzer-monitor.pid"

    logging.basicConfig(
        filename=log_datei,
        filemode="a",
        level=logging.INFO,
        format="%(asctime)s - %(message)s",
        encoding="utf-8"
    )


def eingeloggte_nutzer_ermitteln():
    users = psutil.users()

    if users:
        for user in users:
            ergebnis = (
                f"Benutzer: {user.name}, "
                f"Terminal: {user.terminal}, "
                f"Host: {user.host}"
            )
            logging.info(ergebnis)
    else:
        logging.info("Keine eingeloggten Benutzer gefunden.")


def benutzer_anmeldungen_ueberwachen(pruefintervall=5):
    bekannte_benutzer = set()
    erster_durchlauf = True
    logging.info("Benutzerüberwachung gestartet.")

    with open(pid_datei, "w", encoding="utf-8") as datei:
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
            eingeloggte_nutzer_ermitteln()

            for name, terminal, host in sorted(neue_anmeldungen):
                if not erster_durchlauf:
                    ergebnis = (
                        f"Neue Anmeldung: Benutzer: {name}, "
                        f"Terminal: {terminal}, Host: {host}"
                    )
                    logging.info(ergebnis)

            for name, terminal, host in sorted(abmeldungen):
                ergebnis = (
                    f"Abmeldung: Benutzer: {name}, "
                    f"Terminal: {terminal}, Host: {host}"
                )
                logging.info(ergebnis)

        bekannte_benutzer = aktuelle_benutzer
        erster_durchlauf = False
        time.sleep(pruefintervall)


def ueberwachung_laeuft():
    if not os.path.exists(pid_datei):
        return False

    try:
        with open(pid_datei, "r", encoding="utf-8") as datei:
            pid = int(datei.read().strip())
        return psutil.pid_exists(pid)
    except (OSError, ValueError):
        return False


def ueberwachung_starten():
    if ueberwachung_laeuft():
        print("Die Benutzerüberwachung läuft bereits.")
        return

    pythonw = os.path.join(
        os.path.dirname(sys.executable),
        "pythonw.exe"
    )
    interpreter = pythonw if os.path.exists(pythonw) else sys.executable

    subprocess.Popen(
        [interpreter, os.path.abspath(__file__), "--monitor", "--log-ordner", str(log_ordner)],
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        | subprocess.DETACHED_PROCESS,
        close_fds=True
    )
    print("Benutzerüberwachung wurde im Hintergrund gestartet.")


def ueberwachung_stoppen():
    if not os.path.exists(pid_datei):
        print("Die Benutzerüberwachung läuft nicht.")
        return

    try:
        with open(pid_datei, "r", encoding="utf-8") as datei:
            pid = int(datei.read().strip())
        logging.info("Benutzerüberwachung wurde beendet.")
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except (OSError, ValueError):
        pass

    if os.path.exists(pid_datei):
        os.remove(pid_datei)
    print("Benutzerüberwachung wurde beendet.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", action="store_true")
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--monitor", action="store_true")
    parser.add_argument("--log-ordner", type=Path, default=Path("logs"),
                        help="Speicherort der Nutzer-Logs")
    argumente = parser.parse_args()
    logpfad_konfigurieren(argumente.log_ordner)

    if argumente.stop:
        ueberwachung_stoppen()
    elif argumente.monitor:
        benutzer_anmeldungen_ueberwachen()
    else:
        ueberwachung_starten()

# Starten: python BenutzerAuslesen.py --log-ordner logs
# PID-Datei: logs/benutzer-monitor.pid
# Beenden: python BenutzerAuslesen.py --stop --log-ordner logs
# Logdatei: logs/benutzer.log
