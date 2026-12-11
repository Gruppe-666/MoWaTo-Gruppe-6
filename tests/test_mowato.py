import json

import pytest

from src.client import mowato


BEISPIEL_MESSWERTE = {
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


def test_main_gibt_gueltiges_json_aus(monkeypatch, capsys):
    monkeypatch.setattr(
        mowato.sammler,
        "alle_messwerte_ermitteln",
        lambda prozesslimit, temperatur_als_admin=False: BEISPIEL_MESSWERTE,
    )

    assert mowato.main(["--format", "json"]) == 0

    ausgabe = json.loads(capsys.readouterr().out)
    assert ausgabe == BEISPIEL_MESSWERTE


def test_main_schreibt_messwerte_auf_angegebenen_json_pfad(
    monkeypatch,
    tmp_path,
    capsys,
):
    json_datei = tmp_path / "messwerte.json"
    monkeypatch.setattr(
        mowato.sammler,
        "alle_messwerte_ermitteln",
        lambda prozesslimit, temperatur_als_admin=False: BEISPIEL_MESSWERTE,
    )

    assert mowato.main(["--json-datei", str(json_datei)]) == 0

    assert json.loads(json_datei.read_text(encoding="utf-8")) == (
        BEISPIEL_MESSWERTE
    )
    assert capsys.readouterr().out == ""


def test_autostart_option_delegiert_an_windows_adapter(monkeypatch, tmp_path):
    aufrufe = []
    monkeypatch.setattr(
        mowato.windows_aufgabe,
        "autostart_einrichten",
        lambda *args: aufrufe.append(args) or 0,
    )
    json_datei = tmp_path / "messwerte.json"

    ergebnis = mowato.main([
        "--install-autostart",
        "--json-datei",
        str(json_datei),
        "--prozesslimit",
        "3",
    ])

    assert ergebnis == 0
    assert aufrufe == [(mowato.__file__, str(json_datei), 3)]


def test_prozesslimit_muss_mindestens_eins_sein():
    with pytest.raises(ValueError):
        mowato.main(["--prozesslimit", "0"])


def test_temperatur_als_admin_wird_an_sammler_weitergegeben(monkeypatch, capsys):
    aufrufe = []

    def falscher_sammler(prozesslimit, temperatur_als_admin=False):
        aufrufe.append(temperatur_als_admin)
        return BEISPIEL_MESSWERTE

    monkeypatch.setattr(mowato.sammler, "alle_messwerte_ermitteln", falscher_sammler)

    mowato.main(["--format", "json"])
    mowato.main(["--format", "json", "--temperatur-als-admin"])

    assert aufrufe == [False, True]
