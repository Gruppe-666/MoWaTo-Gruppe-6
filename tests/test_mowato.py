import json
from types import SimpleNamespace

from src.client import mowato


def test_festplatten_werden_als_datenstruktur_ermittelt(monkeypatch):
    partition = SimpleNamespace(
        mountpoint="/",
        device="/dev/test",
        fstype="ext4",
    )
    speicher = SimpleNamespace(total=1024 ** 3, free=512 * 1024 ** 2, percent=50)
    monkeypatch.setattr(
        mowato.psutil,
        "disk_partitions",
        lambda all=False: [partition],
    )
    monkeypatch.setattr(mowato.psutil, "disk_usage", lambda pfad: speicher)

    ergebnis = mowato.festplatten_ermitteln()

    assert ergebnis == [{
        "pfad": "/",
        "geraetetyp": "/dev/test",
        "dateisystem": "ext4",
        "gesamt_gib": 1.0,
        "frei_gib": 0.5,
        "auslastung_prozent": 50,
    }]


def test_ressourcenintensive_prozesse_werden_nach_cpu_und_ram_sortiert(monkeypatch):
    prozessdaten = [
        SimpleNamespace(info={
            "pid": 1,
            "name": "cpu-last",
            "cpu_percent": 30,
            "memory_percent": 5,
        }),
        SimpleNamespace(info={
            "pid": 2,
            "name": "ram-last",
            "cpu_percent": 10,
            "memory_percent": 40,
        }),
    ]
    monkeypatch.setattr(
        mowato.psutil,
        "process_iter",
        lambda attrs: prozessdaten,
    )
    monkeypatch.setattr(mowato.psutil, "pids", lambda: [1, 2])

    ergebnis = mowato.ressourcenintensive_prozesse_ermitteln(limit=1)

    assert ergebnis["anzahl"] == 2
    assert ergebnis["nach_cpu"][0]["name"] == "cpu-last"
    assert ergebnis["nach_ram"][0]["name"] == "ram-last"


def test_temperaturwerte_behandeln_keine_sensoren(monkeypatch):
    def keine_sensoren():
        raise NotImplementedError

    monkeypatch.setattr(mowato.os, "name", "posix")
    monkeypatch.setattr(
        mowato.psutil,
        "sensors_temperatures",
        keine_sensoren,
        raising=False,
    )

    ergebnis = mowato.temperaturwerte_ermitteln()

    assert ergebnis["status"] == "nicht_verfuegbar"
    assert ergebnis["werte"] == []


def test_temperatur_sensor_filter_behaelt_cores_und_hotspots():
    assert mowato.temperatur_sensor_ist_relevant("CPU Core #1")
    assert mowato.temperatur_sensor_ist_relevant("GPU Hot Spot")
    assert mowato.temperatur_sensor_ist_relevant("IOD Hotspot")
    assert not mowato.temperatur_sensor_ist_relevant("CPU Package")
    assert not mowato.temperatur_sensor_ist_relevant("GPU VR SoC")


def test_json_datei_wird_mit_neuesten_messwerten_ueberschrieben(tmp_path):
    json_datei = tmp_path / "MoWaTo" / "messwerte.json"
    json_datei.parent.mkdir()
    json_datei.write_text('{"alt": true}', encoding="utf-8")
    messwerte = {"neu": True, "temperatur": {"werte": []}}

    mowato.messwerte_json_schreiben(messwerte, json_datei)

    assert json.loads(json_datei.read_text(encoding="utf-8")) == messwerte
    assert [datei.name for datei in json_datei.parent.iterdir()] == [
        "messwerte.json",
    ]


def test_hintergrund_interpreter_nutzt_pythonw_wenn_verfuegbar(tmp_path):
    python_executable = tmp_path / "python.exe"
    pythonw_executable = tmp_path / "pythonw.exe"
    pythonw_executable.touch()

    ergebnis = mowato.hintergrund_interpreter_ermitteln(
        python_executable,
        betriebssystem="nt",
    )

    assert ergebnis == str(pythonw_executable)


def test_hintergrund_interpreter_nutzt_pythonw_fallback(tmp_path):
    python_executable = tmp_path / "python.exe"

    ergebnis = mowato.hintergrund_interpreter_ermitteln(
        python_executable,
        betriebssystem="nt",
    )

    assert ergebnis == str(python_executable)


def test_main_schreibt_messwerte_auf_angegebenen_json_pfad(
    monkeypatch,
    tmp_path,
    capsys,
):
    json_datei = tmp_path / "messwerte.json"
    monkeypatch.setattr(
        mowato,
        "alle_messwerte_ermitteln",
        lambda prozesslimit: {"zeitpunkt": "test"},
    )

    assert mowato.main(["--json-datei", str(json_datei)]) == 0

    assert json.loads(json_datei.read_text(encoding="utf-8")) == {
        "zeitpunkt": "test",
    }
    assert capsys.readouterr().out == ""


def test_main_gibt_gueltiges_json_aus(monkeypatch, capsys):
    messwerte = {
        "zeitpunkt": "2026-01-01T12:00:00",
        "system": {
            "rechnername": "test-rechner",
            "betriebssystem": "Linux",
            "betriebssystemversion": "test",
            "prozessor": "test",
            "cpu_auslastung_prozent": 10,
            "cpu_kerne_physisch": 2,
            "cpu_kerne_logisch": 4,
            "ram": {
                "gesamt_gib": 8,
                "verfuegbar_gib": 4,
                "auslastung_prozent": 50,
            },
        },
        "festplatten": [],
        "prozesse": {"anzahl": 0, "nach_cpu": [], "nach_ram": []},
        "angemeldete_benutzer": [],
        "uptime": {
            "startzeit": "2026-01-01T11:00:00",
            "laufzeit_sekunden": 3600,
        },
        "temperatur": {"status": "nicht_verfuegbar", "werte": []},
    }
    monkeypatch.setattr(
        mowato,
        "alle_messwerte_ermitteln",
        lambda prozesslimit: messwerte,
    )
    monkeypatch.setattr(
        mowato,
        "ressourcenintensive_prozesse_ermitteln",
        lambda limit: messwerte["prozesse"],
    )

    assert mowato.main(["--format", "json", "--prozesslimit", "5"]) == 0
    ausgabe = capsys.readouterr().out
    assert '"rechnername": "test-rechner"' in ausgabe
    assert '"laufzeit_sekunden": 3600' in ausgabe


def test_temperaturwerte_werden_aus_erhoehter_json_messung_uebernommen(monkeypatch):
    monkeypatch.setattr(mowato.os, "name", "nt")
    monkeypatch.setattr(
        mowato.importlib.util,
        "find_spec",
        lambda name: object(),
    )
    monkeypatch.setattr(
        mowato.temperatur_modul,
        "powershell_erhoehung_noetig",
        lambda: True,
    )
    erwartete_messung = {
        "status": "verfuegbar",
        "werte": [{
            "geraet": "CPU",
            "hardware": "Prozessor",
            "sensor": "CPU Package",
            "temperatur_celsius": 54.2,
        }],
    }

    def erhoehte_messung(skript_datei, skript_argumente):
        assert skript_datei.endswith("mowato.py")
        assert "--format" in skript_argumente
        return (
            '{"temperatur": '
            '{"status": "verfuegbar", "werte": ['
            '{"geraet": "CPU", "hardware": "Prozessor", '
            '"sensor": "CPU Package", "temperatur_celsius": 54.2}'
            ']}}',
            0,
        )

    monkeypatch.setattr(
        mowato.temperatur_modul,
        "powershell_mit_admin_starten",
        erhoehte_messung,
    )

    assert mowato.temperaturwerte_ermitteln() == erwartete_messung
