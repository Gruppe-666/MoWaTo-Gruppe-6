"""Modul messung: erfasst alle Messwerte des Rechners mit psutil.

Jede Funktion misst genau einen Bereich (CPU, RAM, Festplatten, ...) und gibt
ein Dictionary oder eine Liste zurück. Diese Werte lassen sich direkt als JSON
speichern oder senden. alles_messen() setzt alle Bereiche zusammen.

Läuft unter Windows und Linux. Was ein Rechner nicht liefert (Akku,
CPU-Frequenz, Temperatur), ist None oder eine leere Liste.
"""

import platform
import socket
import time
from datetime import datetime

import psutil

from src.client.temperatur import temperatur_ermitteln

# Dateisysteme, die keine echten Festplatten sind. Snap-Pakete unter Linux
# sind z. B. squashfs-Abbilder, die immer zu 100 % belegt sind. Ohne diesen
# Filter gäbe es auf jedem Ubuntu-Rechner dauernd einen Festplatten-Alarm.
# iso9660 und udf sind CDs und DVDs, die ebenfalls immer "voll" sind.
KEINE_FESTPLATTE = {"squashfs", "iso9660", "udf"}


def in_gib(anzahl_bytes):
    """Wandelt Bytes in Gibibyte (GiB) um, gerundet auf zwei Stellen."""
    return round(anzahl_bytes / 1024**3, 2)


def in_mib(anzahl_bytes):
    """Wandelt Bytes in Mebibyte (MiB) um, gerundet auf eine Stelle."""
    return round(anzahl_bytes / 1024**2, 1)


def zeitpunkt_jetzt():
    """Gibt die aktuelle Ortszeit im ISO-Format ohne Zeitzone zurück."""
    # Ohne Zeitzone, weil das Backend das so verlangt (docs/API.md).
    return datetime.now().isoformat(timespec="seconds")


def system_ermitteln():
    """Ermittelt Rechnername, Betriebssystem und Prozessor."""
    return {
        "rechnername": socket.gethostname(),
        "betriebssystem": platform.system(),
        "betriebssystemversion": platform.release(),
        "betriebssystem_build": platform.version(),
        "architektur": platform.machine(),
        "prozessor": platform.processor() or None,
        "python_version": platform.python_version(),
    }


def cpu_ermitteln(messdauer=0.5):
    """Misst die CPU-Auslastung über messdauer Sekunden, gesamt und je Kern.

    psutil vergleicht dafür zwei Zeitpunkte. Darum wartet die Funktion
    messdauer Sekunden.
    """
    je_kern = psutil.cpu_percent(interval=messdauer, percpu=True)
    gesamt = round(sum(je_kern) / len(je_kern), 1) if je_kern else 0.0

    frequenz = psutil.cpu_freq()
    try:
        last_1, last_5, last_15 = psutil.getloadavg()
        lastdurchschnitt = [round(last_1, 2), round(last_5, 2), round(last_15, 2)]
    except (AttributeError, OSError):
        lastdurchschnitt = None

    return {
        "auslastung_prozent": gesamt,
        "auslastung_je_kern_prozent": je_kern,
        "kerne_physisch": psutil.cpu_count(logical=False),
        "kerne_logisch": psutil.cpu_count(logical=True),
        "frequenz_mhz": round(frequenz.current) if frequenz else None,
        "frequenz_max_mhz": round(frequenz.max) if frequenz and frequenz.max else None,
        # Durchschnittliche Anzahl wartender Prozesse über 1, 5 und 15 Minuten.
        "lastdurchschnitt": lastdurchschnitt,
    }


def ram_ermitteln():
    """Ermittelt Arbeitsspeicher und Auslagerungsspeicher (Swap)."""
    ram = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return {
        "gesamt_gib": in_gib(ram.total),
        "verfuegbar_gib": in_gib(ram.available),
        "belegt_gib": in_gib(ram.total - ram.available),
        "auslastung_prozent": ram.percent,
        "swap_gesamt_gib": in_gib(swap.total),
        "swap_belegt_gib": in_gib(swap.used),
        "swap_auslastung_prozent": swap.percent,
    }


def ist_echte_festplatte(partition):
    """Prüft, ob eine Partition eine echte Festplatte ist (kein CD, kein Snap)."""
    if partition.fstype.lower() in KEINE_FESTPLATTE:
        return False
    # Leere CD-Laufwerke unter Windows haben die Option "cdrom".
    return "cdrom" not in partition.opts


def festplatten_ermitteln():
    """Ermittelt Größe und Belegung aller echten Festplatten."""
    festplatten = []
    bereits_gesehen = set()

    for partition in psutil.disk_partitions(all=False):
        if partition.mountpoint in bereits_gesehen:
            continue
        if not ist_echte_festplatte(partition):
            continue
        bereits_gesehen.add(partition.mountpoint)

        try:
            belegung = psutil.disk_usage(partition.mountpoint)
        except OSError:
            # Kommt vor bei Laufwerken ohne Medium oder ohne Leserechte.
            continue
        if belegung.total == 0:
            continue

        festplatten.append({
            "pfad": partition.mountpoint,
            "geraet": partition.device,
            "dateisystem": partition.fstype,
            "gesamt_gib": in_gib(belegung.total),
            "belegt_gib": in_gib(belegung.used),
            "frei_gib": in_gib(belegung.free),
            "auslastung_prozent": belegung.percent,
        })
    return festplatten


def netzwerk_ermitteln():
    """Ermittelt gesendete und empfangene Daten sowie die Netzwerkkarten."""
    zaehler = psutil.net_io_counters()
    status_je_karte = psutil.net_if_stats()
    adressen_je_karte = psutil.net_if_addrs()

    karten = []
    for name, status in sorted(status_je_karte.items()):
        ipv4 = [
            adresse.address
            for adresse in adressen_je_karte.get(name, [])
            if adresse.family == socket.AF_INET
        ]
        # 127.0.0.1 ist der Rechner selbst und sagt nichts über das Netz.
        if ipv4 == ["127.0.0.1"]:
            continue
        karten.append({
            "name": name,
            "aktiv": status.isup,
            "geschwindigkeit_mbit": status.speed or None,
            "ipv4": ipv4,
        })

    return {
        # Zähler seit dem Systemstart.
        "gesendet_mib": in_mib(zaehler.bytes_sent),
        "empfangen_mib": in_mib(zaehler.bytes_recv),
        "fehler_eingehend": zaehler.errin,
        "fehler_ausgehend": zaehler.errout,
        "karten": karten,
    }


def prozesse_vorbereiten():
    """Holt alle Prozesse und startet bei jedem die CPU-Messung.

    psutil kann die CPU-Last eines Prozesses nur als Unterschied zwischen
    zwei Abrufen berechnen. Der erste Abruf liefert immer 0. Diese Funktion
    macht den ersten Abruf, prozesse_auswerten() später den zweiten.
    """
    prozesse = []
    for prozess in psutil.process_iter(["pid", "name", "username"]):
        try:
            prozess.cpu_percent(interval=None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        prozesse.append(prozess)
    return prozesse


def prozesse_auswerten(prozesse, prozesslimit=5):
    """Liest CPU- und RAM-Last der Prozesse und gibt die größten zurück."""
    kerne = psutil.cpu_count(logical=True) or 1
    liste = []

    for prozess in prozesse:
        # PID 0 ist unter Windows der "Leerlaufprozess". Er zeigt die freie
        # CPU-Zeit an und wäre sonst immer der "größte" Prozess.
        if prozess.info["pid"] == 0:
            continue
        try:
            # psutil zählt je Kern bis 100 %. Geteilt durch die Kerne ergibt
            # sich der Anteil an der ganzen CPU, wie im Task-Manager.
            cpu = prozess.cpu_percent(interval=None) / kerne
            ram = prozess.memory_percent()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        liste.append({
            "pid": prozess.info["pid"],
            "name": prozess.info["name"],
            "benutzer": prozess.info["username"],
            "cpu_prozent": round(cpu, 1),
            "ram_prozent": round(ram, 1),
        })

    nach_cpu = sorted(liste, key=lambda eintrag: eintrag["cpu_prozent"], reverse=True)
    nach_ram = sorted(liste, key=lambda eintrag: eintrag["ram_prozent"], reverse=True)
    return {
        "anzahl": len(prozesse),
        "nach_cpu": nach_cpu[:prozesslimit],
        "nach_ram": nach_ram[:prozesslimit],
    }


def benutzer_ermitteln():
    """Ermittelt die angemeldeten Benutzer mit Anmeldezeit."""
    return [
        {
            "name": benutzer.name,
            "terminal": benutzer.terminal,
            "host": benutzer.host,
            "angemeldet_seit": datetime.fromtimestamp(
                benutzer.started).isoformat(timespec="seconds"),
        }
        for benutzer in psutil.users()
    ]


def laufzeit_ermitteln(jetzt_sekunden=None):
    """Ermittelt Startzeit und Laufzeit des Rechners seit dem letzten Start."""
    startzeit = psutil.boot_time()
    if jetzt_sekunden is None:
        jetzt_sekunden = time.time()
    return {
        "startzeit": datetime.fromtimestamp(startzeit).isoformat(timespec="seconds"),
        "laufzeit_sekunden": max(0, int(jetzt_sekunden - startzeit)),
    }


def akku_ermitteln():
    """Ermittelt den Akkustand oder None, wenn der Rechner keinen Akku hat."""
    # Nicht jedes System kennt sensors_battery, darum getattr mit Ersatzwert.
    akku_funktion = getattr(psutil, "sensors_battery", None)
    akku = akku_funktion() if akku_funktion else None
    if akku is None:
        return None
    return {
        "ladestand_prozent": round(akku.percent),
        "netzteil_angeschlossen": akku.power_plugged,
    }


def alles_messen(prozesslimit=5, messdauer=0.5):
    """Erfasst alle Messwerte und gibt sie als ein Dictionary zurück."""
    zeitpunkt = zeitpunkt_jetzt()

    # Reihenfolge ist wichtig: Die CPU-Messung wartet messdauer Sekunden.
    # Diese Pause nutzen wir gleich mit als Pause zwischen den beiden
    # Abrufen der Prozess-CPU-Last (siehe prozesse_vorbereiten).
    prozesse = prozesse_vorbereiten()
    cpu = cpu_ermitteln(messdauer)

    return {
        "zeitpunkt": zeitpunkt,
        "system": system_ermitteln(),
        "cpu": cpu,
        "ram": ram_ermitteln(),
        "festplatten": festplatten_ermitteln(),
        "netzwerk": netzwerk_ermitteln(),
        "prozesse": prozesse_auswerten(prozesse, prozesslimit),
        "benutzer": benutzer_ermitteln(),
        "laufzeit": laufzeit_ermitteln(),
        "akku": akku_ermitteln(),
        "temperatur": temperatur_ermitteln(),
    }
