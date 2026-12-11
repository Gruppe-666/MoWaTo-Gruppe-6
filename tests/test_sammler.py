from types import SimpleNamespace

from src.client import sammler


def test_festplatten_werden_als_datenstruktur_ermittelt(monkeypatch):
    partition = SimpleNamespace(
        mountpoint="/",
        device="/dev/test",
        fstype="ext4",
    )
    speicher = SimpleNamespace(total=1024 ** 3, free=512 * 1024 ** 2, percent=50)
    monkeypatch.setattr(
        sammler.psutil,
        "disk_partitions",
        lambda all=False: [partition],
    )
    monkeypatch.setattr(sammler.psutil, "disk_usage", lambda pfad: speicher)

    ergebnis = sammler.festplatten_ermitteln()

    assert ergebnis == [{
        "pfad": "/",
        "geraetetyp": "/dev/test",
        "dateisystem": "ext4",
        "gesamt_gib": 1.0,
        "frei_gib": 0.5,
        "auslastung_prozent": 50,
    }]


def test_ressourcenintensive_prozesse_werden_nach_cpu_und_ram_sortiert(
    monkeypatch,
):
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
        sammler.psutil,
        "process_iter",
        lambda attrs: prozessdaten,
    )
    monkeypatch.setattr(sammler.psutil, "pids", lambda: [1, 2])

    ergebnis = sammler.ressourcenintensive_prozesse_ermitteln(prozesslimit=1)

    assert ergebnis["anzahl"] == 2
    assert ergebnis["nach_cpu"][0]["name"] == "cpu-last"
    assert ergebnis["nach_ram"][0]["name"] == "ram-last"


def test_cpu_kerne_werden_einheitlich_ermittelt(monkeypatch):
    monkeypatch.setattr(
        sammler.psutil,
        "cpu_count",
        lambda logical: 8 if logical else 4,
    )

    assert sammler.cpu_kerne_ermitteln() == {"physisch": 4, "logisch": 8}
