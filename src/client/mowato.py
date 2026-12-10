"""Lokaler MoWaTo-Agent: erfasst alle geplanten Messwerte als JSON."""

import argparse
import importlib.util
import json
import os
import platform
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

import psutil

try:
    from .aktivitaetszeit import laufzeit_ermitteln
except ImportError:
    from aktivitaetszeit import laufzeit_ermitteln

try:
    from . import temperatur_auslesen as temperatur_modul
except ImportError:
    import temperatur_auslesen as temperatur_modul


def wert_in_gibibyte(wert):
    """Wandelt Bytes in GiB um."""
    return round(wert / (1024 ** 3), 2)


def systemdaten_ermitteln():
    """Ermittelt Betriebssystem und CPU-/RAM-Auskuenfte."""
    ram = psutil.virtual_memory()
    return {
        "rechnername": socket.gethostname(),
        "betriebssystem": platform.system(),
        "betriebssystemversion": platform.release(),
        "prozessor": platform.processor(),
        "cpu_auslastung_prozent": psutil.cpu_percent(interval=0.2),
        "cpu_kerne_physisch": psutil.cpu_count(logical=False),
        "cpu_kerne_logisch": psutil.cpu_count(logical=True),
        "ram": {
            "gesamt_gib": wert_in_gibibyte(ram.total),
            "verfuegbar_gib": wert_in_gibibyte(ram.available),
            "auslastung_prozent": ram.percent,
        },
    }


def festplatten_ermitteln():
    """Ermittelt alle erreichbaren Laufwerke und Dateisysteme."""
    ergebnisse = []
    pruefung = set()

    for partition in psutil.disk_partitions(all=False):
        if partition.mountpoint in pruefung:
            continue
        pruefung.add(partition.mountpoint)
        try:
            speicher = psutil.disk_usage(partition.mountpoint)
        except (OSError, PermissionError):
            continue

        ergebnisse.append({
            "pfad": partition.mountpoint,
            "geraetetyp": partition.device,
            "dateisystem": partition.fstype,
            "gesamt_gib": wert_in_gibibyte(speicher.total),
            "frei_gib": wert_in_gibibyte(speicher.free),
            "auslastung_prozent": speicher.percent,
        })
    return ergebnisse


def ressourcenintensive_prozesse_ermitteln(limit=5):
    """Ermittelt die Prozesse mit der hoechsten CPU- oder RAM-Auslastung."""
    prozesse = []
    attributes = ["pid", "name", "cpu_percent", "memory_percent"]

    for process in psutil.process_iter(attrs=attributes):
        try:
            daten = process.info
            prozesse.append({
                "pid": daten["pid"],
                "name": daten["name"],
                "cpu_prozent": daten["cpu_percent"] or 0,
                "ram_prozent": daten["memory_percent"] or 0,
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    nach_cpu = sorted(
        prozesse,
        key=lambda prozess: prozess["cpu_prozent"],
        reverse=True,
    )[:limit]
    nach_ram = sorted(
        prozesse,
        key=lambda prozess: prozess["ram_prozent"],
        reverse=True,
    )[:limit]
    return {
        "anzahl": len(psutil.pids()),
        "nach_cpu": nach_cpu,
        "nach_ram": nach_ram,
    }


def angemeldete_benutzer_ermitteln():
    """Ermittelt alle aktuell angemeldeten Benutzer."""
    return [
        {
            "name": user.name,
            "terminal": user.terminal,
            "host": user.host,
        }
        for user in psutil.users()
    ]


def uptime_ermitteln():
    """Ermittelt Startzeit und bisherige Laufzeit des Rechners."""
    startzeit_sekunden = psutil.boot_time()
    laufzeit_sekunden = laufzeit_ermitteln(
        startzeit_sekunden=startzeit_sekunden,
        aktuellezeit_sekunden=time.time(),
    )
    return {
        "startzeit": datetime.fromtimestamp(startzeit_sekunden).isoformat(),
        "laufzeit_sekunden": int(laufzeit_sekunden),
    }


def temperatur_sensor_ist_relevant(sensor_name):
    """Prueft, ob ein Temperatursensor ein Core- oder Hotspot-Sensor ist."""
    name = sensor_name.casefold().replace(" ", "")
    return "core" in name or "hotspot" in name


def temperaturwerte_ermitteln():
    """Ermittelt Temperatursensoren mit Administrator-Unterstützung."""
    if os.name == "nt":
        if importlib.util.find_spec("PyLibreHardwareMonitor") is None:
            try:
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "pip",
                        "install",
                        "PyLibreHardwareMonitor",
                    ],
                    check=True,
                )
            except (OSError, subprocess.CalledProcessError) as fehler:
                return {
                    "status": "nicht_verfuegbar",
                    "werte": [],
                    "hinweis": (
                        "PyLibreHardwareMonitor konnte nicht installiert "
                        f"werden: {fehler}"
                    ),
                }

        if temperatur_modul.powershell_erhoehung_noetig():
            try:
                ausgabe, exit_code = (
                    temperatur_modul.powershell_mit_admin_starten(
                        skript_datei=os.path.abspath(__file__),
                        skript_argumente=[
                            "--format",
                            "json",
                            "--prozesslimit",
                            "1",
                        ],
                    )
                )
                if exit_code != 0:
                    raise OSError(
                        f"Die erweiterte Temperaturmessung endete mit "
                        f"Code {exit_code}: {ausgabe}"
                    )
                messwerte = json.loads(ausgabe)
                return messwerte["temperatur"]
            except (OSError, TimeoutError, json.JSONDecodeError) as fehler:
                return {
                    "status": "nicht_verfuegbar",
                    "werte": [],
                    "hinweis": (
                        "Erhöhte Temperaturmessung fehlgeschlagen: "
                        f"{fehler}"
                    ),
                }

        try:
            from PyLibreHardwareMonitor import Computer

            computer = Computer(IsCpuEnabled=True, IsGpuEnabled=True)
            temperaturen = temperatur_modul.temperaturen_ermitteln(computer)
        except (ImportError, OSError) as fehler:
            return {
                "status": "nicht_verfuegbar",
                "werte": [],
                "hinweis": f"Temperaturmodul konnte nicht gestartet werden: {fehler}",
            }

        werte = []
        for geraet, sensoren in temperaturen.items():
            for hardware_name, sensor_name, temperatur in sensoren:
                if not temperatur_sensor_ist_relevant(sensor_name):
                    continue
                werte.append({
                    "geraet": geraet,
                    "hardware": hardware_name,
                    "sensor": sensor_name,
                    "temperatur_celsius": temperatur,
                })
        if werte:
            return {"status": "verfuegbar", "werte": werte}
        return {
            "status": "nicht_verfuegbar",
            "werte": [],
            "hinweis": "Keine Temperaturwerte gemeldet.",
        }

    try:
        sensors = psutil.sensors_temperatures()
    except (AttributeError, NotImplementedError):
        sensors = {}

    werte = []
    for sensor_name, messwerte in sensors.items():
        for messwert in messwerte:
            label = messwert.label or sensor_name
            if (
                messwert.current is not None
                and temperatur_sensor_ist_relevant(label)
            ):
                werte.append({
                    "geraet": sensor_name,
                    "sensor": label,
                    "temperatur_celsius": messwert.current,
                })
    if werte:
        return {"status": "verfuegbar", "werte": werte}
    return {
        "status": "nicht_verfuegbar",
        "werte": [],
        "hinweis": "Keine Temperatursensoren gemeldet.",
    }


def alle_messwerte_ermitteln(prozesslimit=5):
    """Sammelt alle geplanten Messwerte in einem JSON-faehigen Dictionary."""
    return {
        "zeitpunkt": datetime.now().isoformat(),
        "system": systemdaten_ermitteln(),
        "festplatten": festplatten_ermitteln(),
        "prozesse": ressourcenintensive_prozesse_ermitteln(prozesslimit),
        "angemeldete_benutzer": angemeldete_benutzer_ermitteln(),
        "uptime": uptime_ermitteln(),
        "temperatur": temperaturwerte_ermitteln(),
    }


def json_datei_standaard():
    """Ermittelt den benutzerbezogenen Speicherort der aktuellen JSON-Messung."""
    if os.name == "nt":
        basis = os.environ.get(
            "LOCALAPPDATA",
            str(Path.home() / "AppData" / "Local"),
        )
    else:
        basis = os.environ.get(
            "XDG_STATE_HOME",
            str(Path.home() / ".local" / "state"),
        )
    return Path(basis) / "MoWaTo" / "messwerte.json"


def messwerte_json_schreiben(messwerte, json_datei):
    """Schreibt den neuesten Messstand sicher in eine einzelne JSON-Datei."""
    json_datei = Path(json_datei)
    json_datei.parent.mkdir(parents=True, exist_ok=True)
    temporaere_datei = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=json_datei.parent,
            prefix="messwerte-",
            suffix=".tmp",
            delete=False,
        ) as datei:
            temporaere_datei = Path(datei.name)
            json.dump(messwerte, datei, ensure_ascii=False, indent=2)
            datei.write("\n")
        os.replace(temporaere_datei, json_datei)
    finally:
        if temporaere_datei is not None and temporaere_datei.exists():
            temporaere_datei.unlink()


def hintergrund_interpreter_ermitteln(python_executable=None, betriebssystem=None):
    """Waehlt unter Windows pythonw.exe, damit Hintergrundlaeufe kein Fenster oeffnen."""
    python_executable = Path(
        sys.executable if python_executable is None else python_executable
    )
    betriebssystem = os.name if betriebssystem is None else betriebssystem

    if betriebssystem == "nt":
        pythonw = python_executable.with_name("pythonw.exe")
        if pythonw.is_file():
            return str(pythonw)
    return str(python_executable)


def autostart_einrichten(json_datei, prozesslimit=5):
    """Registriert den Agenten als erhoehte Windows-Aufgabe bei Benutzeranmeldung."""
    if os.name != "nt":
        raise OSError("Der Autostart ist nur unter Windows verfuegbar.")

    if not temperatur_modul.administrator_rechte_ermitteln():
        argumente = [
            "--install-autostart",
            "--json-datei",
            str(json_datei),
            "--prozesslimit",
            str(prozesslimit),
        ]
        ausgabe, exit_code = temperatur_modul.powershell_mit_admin_starten(
            skript_datei=os.path.abspath(__file__),
            skript_argumente=argumente,
        )
        if ausgabe:
            print(ausgabe)
        return exit_code

    task_kommando = subprocess.list2cmdline([
        hintergrund_interpreter_ermitteln(),
        os.path.abspath(__file__),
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


def lese_parameter(argumente=None):
    """Liest Kommandozeilenparameter fuer die Messwerterfassung."""
    parser = argparse.ArgumentParser(
        description="Erfasst alle geplanten lokalen MoWaTo-Messwerte.",
    )
    parser.add_argument(
        "--format",
        choices=["json", "lesbar"],
        default="json",
        help="Ausgabeformat (Standard: json)",
    )
    parser.add_argument(
        "--prozesslimit",
        type=int,
        default=5,
        help="Anzahl angezeigter CPU-/RAM-Prozesse (Standard: 5)",
    )
    parser.add_argument(
        "--json-datei",
        type=Path,
        default=None,
        help="Pfad zur JSON-Datei fuer den neuesten Messstand",
    )
    parser.add_argument(
        "--install-autostart",
        action="store_true",
        help="Windows-Aufgabe fuer einen Messlauf pro Minute einrichten",
    )
    return parser.parse_args(argumente)


def lesbare_ausgabe(messwerte):
    """Formatiert Messwerte fuer eine Ausgabe im Terminal."""
    system = messwerte["system"]
    ram = system["ram"]
    prozesse = messwerte["prozesse"]

    zeilen = [
        f"Rechner: {messwerte['system']['rechnername']}",
        f"System: {system['betriebssystem']} {system['betriebssystemversion']}",
        (
            f"CPU: {system['cpu_auslastung_prozent']} %, "
            f"{system['cpu_kerne_physisch']}/{system['cpu_kerne_logisch']} Kerne"
        ),
        (
            f"RAM: {ram['auslastung_prozent']} % "
            f"({ram['verfuegbar_gib']} GiB verfuegbar)"
        ),
        f"Laufende Prozesse: {prozesse['anzahl']}",
    ]

    zeilen.append("Festplatten:")
    for festplatte in messwerte["festplatten"]:
        zeilen.append(
            f"  {festplatte['pfad']}: {festplatte['auslastung_prozent']} % belegt"
        )

    zeilen.append("Angemeldete Benutzer:")
    for user in messwerte["angemeldete_benutzer"]:
        zeilen.append(
            f"  {user['name']} ({user['terminal']}, {user['host']})"
        )
    if not messwerte["angemeldete_benutzer"]:
        zeilen.append("  Keine Benutzer angemeldet.")

    uptime = messwerte["uptime"]
    zeilen.append(f"Uptime: {uptime['laufzeit_sekunden']} Sekunden")
    zeilen.append(f"Temperaturen: {messwerte['temperatur']['status']}")
    for temperatur in messwerte["temperatur"]["werte"]:
        zeilen.append(
            f"  {temperatur['geraet']} - {temperatur['sensor']}: "
            f"{temperatur['temperatur_celsius']} C"
        )
    return "\n".join(zeilen)


def main(argumente=None):
    """Erfasst und gibt alle Messwerte im gewaehlten Format aus."""
    parameter = lese_parameter(argumente)
    if parameter.prozesslimit < 1:
        raise ValueError("Das Prozesslimit muss mindestens 1 sein.")
    if parameter.install_autostart:
        return autostart_einrichten(
            parameter.json_datei or json_datei_standaard(),
            parameter.prozesslimit,
        )

    messwerte = alle_messwerte_ermitteln(parameter.prozesslimit)

    if parameter.json_datei is not None:
        messwerte_json_schreiben(messwerte, parameter.json_datei)
        return 0

    if parameter.format == "json":
        print(json.dumps(messwerte, ensure_ascii=False, indent=2))
    else:
        print(lesbare_ausgabe(messwerte))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
