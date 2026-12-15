"""Modul autostart: richtet den minütlichen Lauf des Agenten ein (Entscheidung 0003).

Windows: Aufgabe "MoWaTo-Agent" in der Aufgabenplanung (schtasks), ohne
         Administratorrechte (Entscheidung 0009).
Linux:   systemd-Timer für den angemeldeten Benutzer (systemctl --user).

Die Funktionen, die Befehle und Dateiinhalte bauen, ändern nichts am System.
So lassen sie sich unter jedem Betriebssystem testen. Nur die Funktionen
*_einrichten und *_entfernen rufen wirklich schtasks oder systemctl auf.

Der Agent läuft auf zwei Arten: aus dem Repository mit Python (python
mowato.py) oder als fertige Datei, die PyInstaller gebaut hat
(mowato-agent.exe bzw. mowato-agent, siehe docs/Deployment.md). Im zweiten
Fall gibt es weder Python noch mowato.py, die Datei startet sich selbst.
"""

import os
import subprocess
import sys
from pathlib import Path

AUFGABENNAME = "MoWaTo-Agent"
# Name der alten Aufgabe aus mowato.py --install-autostart. Sie startet ein
# Skript, das es nicht mehr gibt, und wird beim Einrichten mit entfernt.
ALTER_AUFGABENNAME = "MoWaTo-Monitoring"
SYSTEMD_NAME = "mowato-agent"

# Startdatei im Hauptverzeichnis des Repositorys (mowato.py).
STARTDATEI = Path(__file__).resolve().parents[2] / "mowato.py"


def hintergrund_interpreter(python=None, betriebssystem=None):
    """Wählt unter Windows die Variante ohne Fenster, falls es sie gibt.

    Die Regel ist bei Python und beim fertigen Agenten gleich: Hinter den
    Namen kommt ein "w" (python.exe -> pythonw.exe, mowato-agent.exe ->
    mowato-agentw.exe). So geht nicht jede Minute ein schwarzes Fenster auf.
    """
    python = Path(python or sys.executable)
    betriebssystem = betriebssystem or os.name
    if betriebssystem == "nt":
        ohne_fenster = python.with_name(python.stem + "w" + python.suffix)
        if ohne_fenster.is_file():
            return str(ohne_fenster)
    return str(python)


def startprogramm(eingefroren=None, programm=None, betriebssystem=None):
    """Gibt (Programm, Startdatei) für den Autostart zurück.

    PyInstaller setzt sys.frozen in der fertigen Datei ("eingefroren").
    Dann ist sys.executable der Agent selbst, und es gibt keine Startdatei.
    """
    if eingefroren is None:
        eingefroren = getattr(sys, "frozen", False)
    programm = hintergrund_interpreter(programm, betriebssystem)
    if eingefroren:
        return programm, None
    return programm, STARTDATEI


def aufruf_teile(programm, startdatei):
    """Baut den Aufruf als Liste: Programm, ggf. Startdatei, Befehl lauf."""
    teile = [str(programm)]
    if startdatei is not None:
        teile.append(str(startdatei))
    teile.append("lauf")
    return teile


def windows_befehle(python, startdatei):
    """Baut die schtasks-Befehle, die die Aufgabe anlegen und sofort starten."""
    # list2cmdline setzt Anführungszeichen um Pfade mit Leerzeichen.
    aufruf = subprocess.list2cmdline(aufruf_teile(python, startdatei))
    return [
        ["schtasks", "/Create", "/F", "/TN", AUFGABENNAME,
         "/SC", "MINUTE", "/MO", "1", "/TR", aufruf],
        ["schtasks", "/Run", "/TN", AUFGABENNAME],
    ]


def systemd_ordner():
    """Gibt den Ordner für systemd-Dateien des Benutzers zurück."""
    basis = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(basis) / "systemd" / "user"


def systemd_dateien(python, startdatei):
    """Baut den Inhalt der .service- und .timer-Datei für systemd."""
    # systemd trennt an Leerzeichen, darum jeder Pfad in Anführungszeichen.
    exec_start = f'"{python}"'
    if startdatei is not None:
        exec_start += f' "{startdatei}"'
    service = (
        "[Unit]\n"
        "Description=MoWaTo-Agent: ein Messlauf\n"
        "\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"ExecStart={exec_start} lauf\n"
    )
    timer = (
        "[Unit]\n"
        "Description=MoWaTo-Agent jede Minute starten\n"
        "\n"
        "[Timer]\n"
        "OnBootSec=1min\n"
        "OnUnitActiveSec=1min\n"
        "\n"
        "[Install]\n"
        "WantedBy=timers.target\n"
    )
    return {f"{SYSTEMD_NAME}.service": service, f"{SYSTEMD_NAME}.timer": timer}


def befehl_ausfuehren(befehl, pruefen=True):
    """Führt einen Befehl aus und gibt das Ergebnis zurück."""
    return subprocess.run(befehl, check=pruefen, capture_output=True, text=True)


def windows_einrichten(ausfuehren=befehl_ausfuehren):
    """Legt die Windows-Aufgabe an und startet sie einmal sofort."""
    ausfuehren(["schtasks", "/Delete", "/F", "/TN", ALTER_AUFGABENNAME], pruefen=False)
    for befehl in windows_befehle(*startprogramm()):
        ausfuehren(befehl)
    return f"Windows-Aufgabe {AUFGABENNAME} eingerichtet (jede Minute)."


def windows_entfernen(ausfuehren=befehl_ausfuehren):
    """Löscht die Windows-Aufgabe."""
    ausfuehren(["schtasks", "/Delete", "/F", "/TN", AUFGABENNAME])
    return f"Windows-Aufgabe {AUFGABENNAME} entfernt."


def linux_einrichten(ausfuehren=befehl_ausfuehren, ordner=None):
    """Schreibt die systemd-Dateien und startet den Timer."""
    ordner = Path(ordner or systemd_ordner())
    ordner.mkdir(parents=True, exist_ok=True)
    for name, inhalt in systemd_dateien(*startprogramm()).items():
        (ordner / name).write_text(inhalt, encoding="utf-8")

    ausfuehren(["systemctl", "--user", "daemon-reload"])
    ausfuehren(["systemctl", "--user", "enable", "--now", f"{SYSTEMD_NAME}.timer"])
    return (
        f"systemd-Timer {SYSTEMD_NAME}.timer eingerichtet (jede Minute).\n"
        "Er läuft, solange du angemeldet bist. Damit er auch ohne Anmeldung "
        "läuft: loginctl enable-linger"
    )


def linux_entfernen(ausfuehren=befehl_ausfuehren, ordner=None):
    """Stoppt den Timer und löscht die systemd-Dateien."""
    ordner = Path(ordner or systemd_ordner())
    ausfuehren(["systemctl", "--user", "disable", "--now", f"{SYSTEMD_NAME}.timer"],
               pruefen=False)
    for name in systemd_dateien("", ""):
        (ordner / name).unlink(missing_ok=True)
    ausfuehren(["systemctl", "--user", "daemon-reload"])
    return f"systemd-Timer {SYSTEMD_NAME}.timer entfernt."


def autostart_einrichten():
    """Richtet den Autostart passend zum Betriebssystem ein."""
    if os.name == "nt":
        return windows_einrichten()
    if sys.platform.startswith("linux"):
        return linux_einrichten()
    raise OSError("Autostart gibt es nur für Windows und Linux.")


def autostart_entfernen():
    """Entfernt den Autostart passend zum Betriebssystem."""
    if os.name == "nt":
        return windows_entfernen()
    if sys.platform.startswith("linux"):
        return linux_entfernen()
    raise OSError("Autostart gibt es nur für Windows und Linux.")
