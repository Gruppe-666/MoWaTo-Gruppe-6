"""Windows-Integration fuer Rechte, Hintergrundprozesse und Aufgabenplanung."""

import base64
import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def administrator_rechte_ermitteln():
    """Prueft unter Windows, ob das Programm Administratorrechte hat."""
    if os.name != "nt":
        return False
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


def powershell_erhoehung_noetig():
    """Prueft, ob fuer den aktuellen Prozess eine UAC-Erhoehung noetig ist."""
    return os.name == "nt" and not administrator_rechte_ermitteln()


def powershell_mit_admin_starten(skript_datei, skript_argumente):
    """Startet ein Skript mit UAC und gibt dessen Ausgabe und Exitcode zurueck."""
    powershell = shutil.which("powershell.exe")
    if powershell is None:
        raise FileNotFoundError("Windows PowerShell wurde nicht gefunden.")

    aufruf = [
        sys.executable,
        str(skript_datei),
        *[str(argument) for argument in skript_argumente],
    ]
    powershell_aufruf = "& " + " ".join(
        "'" + argument.replace("'", "''") + "'"
        for argument in aufruf
    )
    datei_nr, temporaere_datei = tempfile.mkstemp(
        prefix="mowato-erhoeht-",
        suffix=".tmp",
    )
    os.close(datei_nr)
    ergebnis_datei = temporaere_datei + ".bereit"
    temporaere_datei_ps = temporaere_datei.replace("'", "''")
    ergebnis_datei_ps = ergebnis_datei.replace("'", "''")
    powershell_skript = (
        f"$ausgabe = ({powershell_aufruf} 2>&1 | Out-String)\n"
        "$exitCode = $LASTEXITCODE\n"
        '$inhalt = $ausgabe + "`n__MOWATO_EXIT_CODE__=" + $exitCode\n'
        f"Set-Content -LiteralPath '{temporaere_datei_ps}' "
        "-Value $inhalt -Encoding UTF8\n"
        f"Move-Item -LiteralPath '{temporaere_datei_ps}' "
        f"-Destination '{ergebnis_datei_ps}'\n"
    )
    kodiertes_skript = base64.b64encode(
        powershell_skript.encode("utf-16le")
    ).decode("ascii")

    try:
        ergebnis = ctypes.windll.shell32.ShellExecuteW(
            None,
            "runas",
            powershell,
            f"-EncodedCommand {kodiertes_skript}",
            os.path.dirname(os.path.abspath(skript_datei)),
            0,
        )
        if ergebnis <= 32:
            raise OSError(
                "Die erhöhte PowerShell konnte nicht gestartet werden "
                f"(ShellExecuteW-Fehler {ergebnis})."
            )

        zeitlimit = time.monotonic() + 120
        while time.monotonic() < zeitlimit:
            if os.path.exists(ergebnis_datei):
                with open(ergebnis_datei, "r", encoding="utf-8-sig") as datei:
                    inhalt = datei.read()

                markierung = "__MOWATO_EXIT_CODE__="
                if markierung not in inhalt:
                    raise OSError("Die Ausgabe aus PowerShell ist unvollstaendig.")
                ausgabe, exit_code = inhalt.rsplit(markierung, 1)
                return ausgabe.rstrip(), int(exit_code.strip())
            time.sleep(0.1)

        raise TimeoutError(
            "Die erhöhte PowerShell hat innerhalb von 120 Sekunden "
            "keine Ausgabe geliefert."
        )
    finally:
        for dateipfad in (temporaere_datei, ergebnis_datei):
            if os.path.exists(dateipfad):
                try:
                    os.remove(dateipfad)
                except OSError as fehler:
                    print(
                        "Temporäre Ausgabedatei konnte nicht entfernt "
                        f"werden: {fehler}"
                    )


def hintergrund_interpreter_ermitteln(
    python_executable=None,
    betriebssystem=None,
):
    """Waehlt unter Windows pythonw.exe fuer fensterlose Hintergrundlaeufe."""
    python_executable = Path(
        sys.executable if python_executable is None else python_executable
    )
    betriebssystem = os.name if betriebssystem is None else betriebssystem
    if betriebssystem == "nt":
        pythonw = python_executable.with_name("pythonw.exe")
        if pythonw.is_file():
            return str(pythonw)
    return str(python_executable)


def autostart_einrichten(skript_datei, json_datei, prozesslimit=5):
    """Registriert eine erhoehte Windows-Aufgabe fuer Messungen pro Minute."""
    if os.name != "nt":
        raise OSError("Der Autostart ist nur unter Windows verfuegbar.")

    if not administrator_rechte_ermitteln():
        argumente = [
            "--install-autostart",
            "--json-datei",
            str(json_datei),
            "--prozesslimit",
            str(prozesslimit),
        ]
        ausgabe, exit_code = powershell_mit_admin_starten(
            skript_datei,
            argumente,
        )
        if ausgabe:
            print(ausgabe)
        return exit_code

    task_kommando = subprocess.list2cmdline([
        hintergrund_interpreter_ermitteln(),
        os.path.abspath(skript_datei),
        "--format",
        "json",
        "--json-datei",
        str(json_datei),
        "--prozesslimit",
        str(prozesslimit),
    ])
    aufgabe = "MoWaTo-Monitoring"
    subprocess.run(
        ["schtasks.exe", "/End", "/TN", aufgabe],
        capture_output=True,
        text=True,
        check=False,
    )
    subprocess.run(
        [
            "schtasks.exe",
            "/Create",
            "/SC",
            "MINUTE",
            "/MO",
            "1",
            "/TN",
            aufgabe,
            "/TR",
            task_kommando,
            "/RL",
            "HIGHEST",
            "/F",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["schtasks.exe", "/Run", "/TN", aufgabe],
        check=True,
        capture_output=True,
        text=True,
    )
    print(
        "Autostart eingerichtet. Die Messwerte werden jede Minute nach "
        f"{json_datei} geschrieben."
    )
    return 0
