"""Erfasst lokale System-, Festplatten-, Prozess- und Benutzerdaten."""

import platform
import socket
import time
from datetime import datetime

import psutil

if __package__:
    from .aktivitaetszeit import laufzeit_ermitteln
    from .temperatur_auslesen import temperaturwerte_ermitteln
else:
    from aktivitaetszeit import laufzeit_ermitteln
    from temperatur_auslesen import temperaturwerte_ermitteln


def wert_in_gibibyte(wert):
    """Wandelt Bytes in GiB um."""
    return round(wert / (1024 ** 3), 2)


def cpu_kerne_ermitteln():
    """Ermittelt die Anzahl physischer und logischer CPU-Kerne."""
    return {
        "physisch": psutil.cpu_count(logical=False),
        "logisch": psutil.cpu_count(logical=True),
    }


def systemdaten_ermitteln():
    """Ermittelt Betriebssystem-, CPU- und RAM-Daten."""
    ram = psutil.virtual_memory()
    cpu_kerne = cpu_kerne_ermitteln()
    return {
        "rechnername": socket.gethostname(),
        "betriebssystem": platform.system(),
        "betriebssystemversion": platform.release(),
        "prozessor": platform.processor(),
        "cpu_auslastung_prozent": psutil.cpu_percent(interval=0.2),
        "cpu_kerne_physisch": cpu_kerne["physisch"],
        "cpu_kerne_logisch": cpu_kerne["logisch"],
        "ram": {
            "gesamt_gib": wert_in_gibibyte(ram.total),
            "verfuegbar_gib": wert_in_gibibyte(ram.available),
            "auslastung_prozent": ram.percent,
        },
    }


def akku_ermitteln():
    """Ermittelt Akkustand und Netzteil oder None, wenn es keinen Akku gibt."""
    akku = psutil.sensors_battery()
    if akku is None:
        return None
    return {
        "ladestand_prozent": round(akku.percent),
        "netzteil_angeschlossen": akku.power_plugged,
    }


def festplatten_ermitteln():
    """Ermittelt die Belegung aller erreichbaren Dateisysteme."""
    ergebnisse = []
    bereits_geprueft = set()

    for partition in psutil.disk_partitions(all=False):
        if partition.mountpoint in bereits_geprueft:
            continue
        bereits_geprueft.add(partition.mountpoint)

        try:
            speicher = psutil.disk_usage(partition.mountpoint)
        except OSError:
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


def plattenplatz_ermitteln(pfad):
    """Liefert rohe Belegungsdaten für ein Dateisystem."""
    return psutil.disk_usage(pfad)


def prozessanzahl_ermitteln():
    """Ermittelt die Anzahl laufender Prozesse."""
    return len(psutil.pids())


def ressourcenintensive_prozesse_ermitteln(prozesslimit=5):
    """Ermittelt Prozesse mit der höchsten CPU- oder RAM-Auslastung."""
    prozesse = []
    prozess_attribute = ["pid", "name", "cpu_percent", "memory_percent"]

    for prozess in psutil.process_iter(attrs=prozess_attribute):
        try:
            daten = prozess.info
            prozesse.append({
                "pid": daten["pid"],
                "name": daten["name"],
                "cpu_prozent": daten["cpu_percent"] or 0,
                "ram_prozent": daten["memory_percent"] or 0,
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    return {
        "anzahl": prozessanzahl_ermitteln(),
        "nach_cpu": sorted(
            prozesse,
            key=lambda prozess: prozess["cpu_prozent"],
            reverse=True,
        )[:prozesslimit],
        "nach_ram": sorted(
            prozesse,
            key=lambda prozess: prozess["ram_prozent"],
            reverse=True,
        )[:prozesslimit],
    }


def angemeldete_benutzer_ermitteln():
    """Ermittelt aktuell angemeldete Benutzer."""
    return [
        {
            "name": benutzer.name,
            "terminal": benutzer.terminal,
            "host": benutzer.host,
        }
        for benutzer in psutil.users()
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


def alle_messwerte_ermitteln(prozesslimit=5, temperatur_als_admin=False):
    """Sammelt alle Messwerte in einem JSON-faehigen Dictionary."""
    return {
        "zeitpunkt": datetime.now().isoformat(),
        "system": systemdaten_ermitteln(),
        "festplatten": festplatten_ermitteln(),
        "prozesse": ressourcenintensive_prozesse_ermitteln(prozesslimit),
        "angemeldete_benutzer": angemeldete_benutzer_ermitteln(),
        "uptime": uptime_ermitteln(),
        "temperatur": temperaturwerte_ermitteln(als_admin=temperatur_als_admin),
    }
