import src.client.temperatur_auslesen as temperatur_modul
from src.client.temperatur_auslesen import (
    temperatur_sensoren_ermitteln,
    temperaturausgabe_erstellen,
    temperaturen_ermitteln,
)


def test_temperatur_sensoren_werden_ausgelesen():
    hardware_daten = {
        "CPU": {
            "Temperature": {
                "CPU Package": 52.3,
                "CPU Core #1": 49.0,
            },
            "Load": {"CPU Total": 20.0},
        }
    }

    ergebnis = temperatur_sensoren_ermitteln(hardware_daten)

    assert ergebnis == [
        ("CPU", "CPU Package", 52.3),
        ("CPU", "CPU Core #1", 49.0),
    ]


def test_temperaturen_werden_fuer_cpu_und_gpu_ermittelt():
    class BeispielComputer:
        cpu = {"Prozessor": {"Temperature": {"CPU Package": 50.0}}}
        gpu = {"Grafikkarte": {"Temperature": {"GPU Core": 60.0}}}

    ergebnis = temperaturen_ermitteln(BeispielComputer())

    assert ergebnis["CPU"] == [("Prozessor", "CPU Package", 50.0)]
    assert ergebnis["GPU"] == [("Grafikkarte", "GPU Core", 60.0)]


def test_fehlende_sensoren_werden_in_der_ausgabe_genannt():
    ausgabe = temperaturausgabe_erstellen({"CPU": [], "GPU": []})

    assert "Keine CPU-Temperaturwerte erhalten." in ausgabe
    assert "Starte PowerShell als Administrator." in ausgabe
    assert "Keine GPU-Temperaturwerte gemeldet." in ausgabe


def test_cpu_hinweis_bei_administratorrechten_nennt_naechsten_pruefschritt():
    ausgabe = temperaturausgabe_erstellen(
        {"CPU": [], "GPU": []},
        als_administrator=True,
    )

    assert "obwohl das Skript als Administrator läuft" in ausgabe
    assert "LibreHardwareMonitor selbst" in ausgabe


def test_sensoren_ohne_wert_werden_nicht_als_temperatur_ausgegeben():
    hardware_daten = {
        "Intel CPU": {
            "Temperature": {
                "CPU Package": None,
                "CPU Core #1": None,
            }
        }
    }

    assert temperatur_sensoren_ermitteln(hardware_daten) == []


def test_temperaturausgabe_enthaelt_sensorname_und_wert():
    ausgabe = temperaturausgabe_erstellen(
        {"CPU": [("Prozessor", "CPU Package", 52.34)], "GPU": []}
    )

    assert "Prozessor - CPU Package: 52.3 C" in ausgabe


def test_normaler_start_oeffnet_erhoehte_powershell(monkeypatch, capsys):
    gestartet = []
    monkeypatch.setattr(
        temperatur_modul,
        "powershell_erhoehung_noetig",
        lambda: True,
    )
    monkeypatch.setattr(
        temperatur_modul,
        "powershell_mit_admin_starten",
        lambda: (gestartet.append(True) or ("CPU Package: 54.0 C", 0)),
    )

    ergebnis = temperatur_modul.main()

    assert ergebnis == 0
    assert gestartet == [True]
    ausgabe = capsys.readouterr().out
    assert "CPU Package: 54.0 C" in ausgabe
    assert "PowerShell" not in ausgabe


def test_fehlgeschlagener_uac_start_gibt_fehlercode_zurueck(
    monkeypatch,
    capsys,
):
    monkeypatch.setattr(
        temperatur_modul,
        "powershell_erhoehung_noetig",
        lambda: True,
    )

    def powershell_start_fehlschlaegt():
        raise OSError("UAC abgelehnt")

    monkeypatch.setattr(
        temperatur_modul,
        "powershell_mit_admin_starten",
        powershell_start_fehlschlaegt,
    )

    assert temperatur_modul.main() == 1
    assert "UAC abgelehnt" in capsys.readouterr().out


def test_exit_code_der_erhoehten_messung_wird_weitergegeben(monkeypatch, capsys):
    monkeypatch.setattr(
        temperatur_modul,
        "powershell_erhoehung_noetig",
        lambda: True,
    )
    monkeypatch.setattr(
        temperatur_modul,
        "powershell_mit_admin_starten",
        lambda: ("Sensorfehler", 1),
    )

    assert temperatur_modul.main() == 1
    assert "Sensorfehler" in capsys.readouterr().out


