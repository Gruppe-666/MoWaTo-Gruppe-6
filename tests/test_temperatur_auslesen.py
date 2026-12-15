import json

from src.client import temperatur_auslesen as temperatur_modul


def test_temperatur_sensoren_behalten_nur_cores_und_hotspots():
    hardware_daten = {
        "CPU": {
            "Temperature": {
                "CPU Package": 52.3,
                "CPU Core #1": 49.0,
                "IOD Hotspot": 48.0,
            },
            "Load": {"CPU Total": 20.0},
        }
    }

    ergebnis = temperatur_modul.temperatur_sensoren_ermitteln(hardware_daten)

    assert ergebnis == [
        ("CPU", "CPU Core #1", 49.0),
        ("CPU", "IOD Hotspot", 48.0),
    ]


def test_temperaturen_werden_fuer_cpu_und_gpu_ermittelt():
    class BeispielComputer:
        cpu = {"Prozessor": {"Temperature": {"CPU Core #1": 50.0}}}
        gpu = {"Grafikkarte": {"Temperature": {"GPU Hot Spot": 60.0}}}

    ergebnis = temperatur_modul.temperaturen_ermitteln(BeispielComputer())

    assert ergebnis["CPU"] == [("Prozessor", "CPU Core #1", 50.0)]
    assert ergebnis["GPU"] == [("Grafikkarte", "GPU Hot Spot", 60.0)]


def test_fehlende_sensoren_werden_in_der_ausgabe_genannt():
    ausgabe = temperatur_modul.temperaturausgabe_erstellen(
        {"CPU": [], "GPU": []}
    )

    assert "Keine CPU-Temperaturwerte erhalten." in ausgabe
    assert "Mit --als-admin erneut starten." in ausgabe
    assert "Keine GPU-Temperaturwerte gemeldet." in ausgabe


def test_cpu_hinweis_bei_administratorrechten_nennt_naechsten_pruefschritt():
    ausgabe = temperatur_modul.temperaturausgabe_erstellen(
        {"CPU": [], "GPU": []},
        als_administrator=True,
    )

    assert "obwohl das Skript als Administrator läuft" in ausgabe
    assert "LibreHardwareMonitor selbst" in ausgabe


def test_sensoren_ohne_wert_werden_nicht_ausgegeben():
    hardware_daten = {
        "Intel CPU": {
            "Temperature": {
                "CPU Core #1": None,
                "CPU Package": 51.0,
            }
        }
    }

    assert temperatur_modul.temperatur_sensoren_ermitteln(
        hardware_daten
    ) == []


def test_temperaturausgabe_enthaelt_sensorname_und_wert():
    ausgabe = temperatur_modul.temperaturausgabe_erstellen({
        "CPU": [("Prozessor", "CPU Core #1", 52.34)],
        "GPU": [],
    })

    assert "Prozessor - CPU Core #1: 52.3 C" in ausgabe


def test_temperaturdaten_werden_aus_erhoehter_messung_uebernommen(
    monkeypatch,
):
    messwerte = {
        "status": "verfuegbar",
        "werte": [{
            "geraet": "CPU",
            "hardware": "Prozessor",
            "sensor": "CPU Core #1",
            "temperatur_celsius": 54.2,
        }],
    }
    monkeypatch.setattr(temperatur_modul.os, "name", "nt")
    monkeypatch.setattr(
        temperatur_modul.windows_aufgabe,
        "powershell_erhoehung_noetig",
        lambda: True,
    )
    aufrufe = []

    def erhoehte_messung(skript_datei, skript_argumente):
        aufrufe.append((skript_datei, skript_argumente))
        return json.dumps(messwerte), 0

    monkeypatch.setattr(
        temperatur_modul.windows_aufgabe,
        "powershell_mit_admin_starten",
        erhoehte_messung,
    )

    assert temperatur_modul.temperaturwerte_ermitteln(als_admin=True) == messwerte
    assert aufrufe == [(temperatur_modul.__file__, ["--json"])]


def test_erhoehungsfehler_wird_als_nicht_verfuegbar_gemeldet(monkeypatch):
    monkeypatch.setattr(temperatur_modul.os, "name", "nt")
    monkeypatch.setattr(
        temperatur_modul.windows_aufgabe,
        "powershell_erhoehung_noetig",
        lambda: True,
    )
    monkeypatch.setattr(
        temperatur_modul.windows_aufgabe,
        "powershell_mit_admin_starten",
        lambda *args: (_ for _ in ()).throw(OSError("UAC abgelehnt")),
    )

    messwerte = temperatur_modul.temperaturwerte_ermitteln(als_admin=True)

    assert messwerte["status"] == "nicht_verfuegbar"
    assert "UAC abgelehnt" in messwerte["hinweis"]


def test_psutil_werte_behandeln_fehlende_sensorunterstuetzung(monkeypatch):
    monkeypatch.setattr(temperatur_modul.os, "name", "posix")
    monkeypatch.setattr(
        temperatur_modul.psutil,
        "sensors_temperatures",
        lambda: (_ for _ in ()).throw(NotImplementedError),
        raising=False,
    )

    messwerte = temperatur_modul.temperaturwerte_ermitteln()

    assert messwerte["status"] == "nicht_verfuegbar"
    assert messwerte["werte"] == []


def test_main_gibt_json_aus(monkeypatch, capsys):
    messwerte = {
        "status": "verfuegbar",
        "werte": [{
            "geraet": "CPU",
            "sensor": "Core #1",
            "temperatur_celsius": 50,
        }],
    }
    monkeypatch.setattr(
        temperatur_modul,
        "temperaturwerte_ermitteln",
        lambda als_admin=False: messwerte,
    )

    assert temperatur_modul.main(["--json"]) == 0
    assert json.loads(capsys.readouterr().out) == messwerte


def test_ohne_als_admin_wird_keine_uac_abfrage_gestartet(monkeypatch):
    monkeypatch.setattr(temperatur_modul.os, "name", "nt")
    monkeypatch.setattr(
        temperatur_modul.windows_aufgabe,
        "powershell_erhoehung_noetig",
        lambda: True,
    )
    uac_aufrufe = []
    monkeypatch.setattr(
        temperatur_modul.windows_aufgabe,
        "powershell_mit_admin_starten",
        lambda *args: uac_aufrufe.append(args),
    )
    gpu_wert = {
        "geraet": "GPU",
        "hardware": "Grafikkarte",
        "sensor": "GPU Hot Spot",
        "temperatur_celsius": 48.0,
    }
    monkeypatch.setattr(
        temperatur_modul,
        "_temperaturdaten_fuer_windows",
        lambda: [gpu_wert],
    )

    messwerte = temperatur_modul.temperaturwerte_ermitteln()

    assert uac_aufrufe == []
    assert messwerte["werte"] == [gpu_wert]
    assert messwerte["hinweis"] == temperatur_modul.HINWEIS_OHNE_ADMIN
