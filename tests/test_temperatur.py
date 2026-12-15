"""Tests für src/client/temperatur.py."""

import sys
from types import SimpleNamespace

from src.client import temperatur


def sensor(label, grad):
    """Baut einen falschen Sensorwert, wie psutil ihn liefert."""
    return SimpleNamespace(label=label, current=grad)


def test_linux_ordnet_cpu_gruppen_zu_und_laesst_leere_werte_weg(monkeypatch):
    sensoren = {
        "coretemp": [sensor("Package id 0", 52.0), sensor("Core 0", 50.0)],
        "nvme": [sensor("Composite", 41.85)],
        "thinkpad": [sensor("", 0.0), sensor("", None)],
    }
    monkeypatch.setattr(temperatur.psutil, "sensors_temperatures",
                        lambda: sensoren, raising=False)

    werte = temperatur.temperaturen_linux()

    assert werte == [
        {"geraet": "CPU", "sensor": "Package id 0", "grad": 52.0},
        {"geraet": "CPU", "sensor": "Core 0", "grad": 50.0},
        {"geraet": "nvme", "sensor": "Composite", "grad": 41.9},
    ]


def test_hoechste_cpu_temperatur_ignoriert_andere_geraete():
    werte = [
        {"geraet": "CPU", "sensor": "Core 0", "grad": 50.0},
        {"geraet": "CPU", "sensor": "Core 1", "grad": 61.0},
        {"geraet": "GPU", "sensor": "Hotspot", "grad": 80.0},
    ]
    assert temperatur.hoechste_cpu_temperatur(werte) == 61.0
    assert temperatur.hoechste_cpu_temperatur([]) is None


def test_ermitteln_linux_mit_cpu_wert(monkeypatch):
    monkeypatch.setattr(temperatur, "temperaturen_linux",
                        lambda: [{"geraet": "CPU", "sensor": "Core 0", "grad": 48.0}])

    ergebnis = temperatur.temperatur_ermitteln(betriebssystem="posix")

    assert ergebnis["cpu_grad"] == 48.0
    assert ergebnis["hinweis"] is None


def test_windows_ohne_cpu_wert_gibt_hinweis(monkeypatch):
    # list() gibt eine leere Liste zurück: "keine Sensoren gefunden".
    monkeypatch.setattr(temperatur, "temperaturen_windows", list)

    ergebnis = temperatur.temperatur_ermitteln(betriebssystem="nt")

    assert ergebnis["cpu_grad"] is None
    assert ergebnis["hinweis"] == temperatur.HINWEIS_WINDOWS


def test_fehler_im_sensorpaket_stoppt_die_messung_nicht(monkeypatch):
    def kaputt():
        raise ImportError("PyLibreHardwareMonitor fehlt")

    monkeypatch.setattr(temperatur, "temperaturen_windows", kaputt)

    ergebnis = temperatur.temperatur_ermitteln(betriebssystem="nt")

    assert ergebnis["cpu_grad"] is None
    assert "PyLibreHardwareMonitor fehlt" in ergebnis["hinweis"]


def test_windows_liest_librehardwaremonitor_ohne_distance_sensoren(monkeypatch):
    class FalscherComputer:
        def __init__(self, **einstellungen):
            self.cpu = {"Intel Core i5": {"Temperature": {
                "CPU Package": 55.0,
                "Core #1 Distance to TjMax": 45.0,
            }}}
            self.gpu = {}

    # Ein falsches Modul in sys.modules: "from PyLibreHardwareMonitor import
    # Computer" findet dann unsere Attrappe statt des echten Pakets.
    falsches_modul = SimpleNamespace(Computer=FalscherComputer)
    monkeypatch.setitem(sys.modules, "PyLibreHardwareMonitor", falsches_modul)

    werte = temperatur.temperaturen_windows()

    assert werte == [{"geraet": "CPU", "sensor": "Intel Core i5 - CPU Package",
                      "grad": 55.0}]
