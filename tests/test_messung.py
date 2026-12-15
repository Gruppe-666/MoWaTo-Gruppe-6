"""Tests für src/client/messung.py.

psutil wird durch Attrappen ersetzt (monkeypatch). So sind die Messwerte
fest und die Tests laufen auf jedem Rechner gleich.
"""

import socket
from types import SimpleNamespace

import psutil

from src.client import messung


def partition(pfad, fstype="ext4", opts="rw"):
    """Baut eine falsche Partition, wie psutil.disk_partitions sie liefert."""
    return SimpleNamespace(mountpoint=pfad, device=f"/dev{pfad}",
                           fstype=fstype, opts=opts)


def test_snap_und_cd_laufwerke_sind_keine_festplatten():
    assert messung.ist_echte_festplatte(partition("/"))
    assert not messung.ist_echte_festplatte(partition("/snap/x", "squashfs"))
    assert not messung.ist_echte_festplatte(partition("D:\\", "", "cdrom"))


def test_festplatten_ohne_snap_ohne_fehler_und_ohne_doppelte(monkeypatch):
    partitionen = [
        partition("/"),
        partition("/"),                          # doppelt
        partition("/snap/core", "squashfs"),     # Snap: immer 100 %
        partition("/kaputt"),                    # wirft OSError
        partition("/leer"),                      # Größe 0
    ]
    belegung = {
        "/": SimpleNamespace(total=100 * 1024**3, used=40 * 1024**3,
                             free=60 * 1024**3, percent=40.0),
        "/leer": SimpleNamespace(total=0, used=0, free=0, percent=0.0),
    }

    def falsche_belegung(pfad):
        if pfad not in belegung:
            raise OSError("kein Medium")
        return belegung[pfad]

    monkeypatch.setattr(messung.psutil, "disk_partitions", lambda all: partitionen)
    monkeypatch.setattr(messung.psutil, "disk_usage", falsche_belegung)

    ergebnis = messung.festplatten_ermitteln()

    assert [platte["pfad"] for platte in ergebnis] == ["/"]
    assert ergebnis[0]["auslastung_prozent"] == 40.0
    assert ergebnis[0]["frei_gib"] == 60.0


def test_cpu_gesamt_ist_mittelwert_der_kerne(monkeypatch):
    monkeypatch.setattr(messung.psutil, "cpu_percent",
                        lambda interval, percpu: [20.0, 40.0, 60.0, 80.0])
    monkeypatch.setattr(messung.psutil, "cpu_freq", lambda: None)
    monkeypatch.setattr(messung.psutil, "cpu_count", lambda logical: 4)
    monkeypatch.setattr(messung.psutil, "getloadavg", lambda: (1.0, 0.5, 0.25))

    cpu = messung.cpu_ermitteln(messdauer=0)

    assert cpu["auslastung_prozent"] == 50.0
    assert cpu["frequenz_mhz"] is None
    assert cpu["lastdurchschnitt"] == [1.0, 0.5, 0.25]


class FalscherProzess:
    """Attrappe für psutil.Process: erster CPU-Abruf 0, zweiter der echte Wert."""

    def __init__(self, pid, name, cpu, ram, verschwindet=False):
        self.info = {"pid": pid, "name": name, "username": "anna"}
        self.cpu_werte = [0.0, cpu]
        self.ram = ram
        self.verschwindet = verschwindet

    def cpu_percent(self, interval=None):
        if self.verschwindet and len(self.cpu_werte) == 1:
            raise psutil.NoSuchProcess(self.info["pid"])
        return self.cpu_werte.pop(0)

    def memory_percent(self):
        return self.ram


def test_prozess_cpu_last_braucht_zwei_abrufe_und_wird_durch_kerne_geteilt(
        monkeypatch):
    prozesse = [
        FalscherProzess(0, "Leerlaufprozess", 700.0, 0.0),
        FalscherProzess(10, "rechner", 200.0, 5.0),
        FalscherProzess(11, "browser", 40.0, 30.0),
        FalscherProzess(12, "weg", 10.0, 1.0, verschwindet=True),
    ]
    monkeypatch.setattr(messung.psutil, "process_iter", lambda attrs: prozesse)
    monkeypatch.setattr(messung.psutil, "cpu_count", lambda logical: 4)

    vorbereitet = messung.prozesse_vorbereiten()
    ergebnis = messung.prozesse_auswerten(vorbereitet, prozesslimit=1)

    assert ergebnis["anzahl"] == 4
    # 200 % auf 4 Kernen sind 50 % der ganzen CPU.
    assert ergebnis["nach_cpu"] == [{"pid": 10, "name": "rechner", "benutzer": "anna",
                                     "cpu_prozent": 50.0, "ram_prozent": 5.0}]
    assert ergebnis["nach_ram"][0]["name"] == "browser"


def test_netzwerk_laesst_nur_loopback_weg(monkeypatch):
    zaehler = SimpleNamespace(bytes_sent=2 * 1024**2, bytes_recv=1024**2,
                              errin=0, errout=1)
    status = {"lo": SimpleNamespace(isup=True, speed=0),
              "eth0": SimpleNamespace(isup=True, speed=1000)}
    adressen = {"lo": [SimpleNamespace(family=socket.AF_INET, address="127.0.0.1")],
                "eth0": [SimpleNamespace(family=socket.AF_INET, address="10.0.0.5")]}
    monkeypatch.setattr(messung.psutil, "net_io_counters", lambda: zaehler)
    monkeypatch.setattr(messung.psutil, "net_if_stats", lambda: status)
    monkeypatch.setattr(messung.psutil, "net_if_addrs", lambda: adressen)

    netzwerk = messung.netzwerk_ermitteln()

    assert netzwerk["gesendet_mib"] == 2.0
    assert netzwerk["karten"] == [{"name": "eth0", "aktiv": True,
                                   "geschwindigkeit_mbit": 1000, "ipv4": ["10.0.0.5"]}]


def test_kein_akku_ergibt_none(monkeypatch):
    monkeypatch.setattr(messung.psutil, "sensors_battery", lambda: None)
    assert messung.akku_ermitteln() is None


def test_akku_mit_ladestand(monkeypatch):
    akku = SimpleNamespace(percent=79.6, power_plugged=False)
    monkeypatch.setattr(messung.psutil, "sensors_battery", lambda: akku)
    assert messung.akku_ermitteln() == {"ladestand_prozent": 80,
                                        "netzteil_angeschlossen": False}


def test_laufzeit_in_sekunden(monkeypatch):
    monkeypatch.setattr(messung.psutil, "boot_time", lambda: 1000.0)
    assert messung.laufzeit_ermitteln(jetzt_sekunden=4600.5)["laufzeit_sekunden"] == 3600


def test_zeitpunkt_hat_keine_zeitzone():
    # Das Backend lehnt Zeitpunkte mit Zeitzone ab (docs/API.md).
    zeitpunkt = messung.zeitpunkt_jetzt()
    assert "+" not in zeitpunkt and not zeitpunkt.endswith("Z")


def test_alles_messen_auf_diesem_rechner():
    # Echte Messung ohne Attrappen: Läuft sie unter Windows und Linux (CI)?
    messwerte = messung.alles_messen(prozesslimit=3, messdauer=0.1)

    assert set(messwerte) == {
        "zeitpunkt", "system", "cpu", "ram", "festplatten", "netzwerk",
        "prozesse", "benutzer", "laufzeit", "akku", "temperatur",
    }
    assert len(messwerte["prozesse"]["nach_cpu"]) <= 3
    assert messwerte["festplatten"], "mindestens eine Festplatte erwartet"
