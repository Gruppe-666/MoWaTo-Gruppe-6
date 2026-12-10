import json

from src.client import json_speicher


def test_json_datei_wird_mit_neuesten_messwerten_ueberschrieben(tmp_path):
    json_datei = tmp_path / "MoWaTo" / "messwerte.json"
    json_datei.parent.mkdir()
    json_datei.write_text('{"alt": true}', encoding="utf-8")
    messwerte = {"neu": True, "temperatur": {"werte": []}}

    json_speicher.messwerte_json_schreiben(messwerte, json_datei)

    assert json.loads(json_datei.read_text(encoding="utf-8")) == messwerte
    assert [datei.name for datei in json_datei.parent.iterdir()] == [
        "messwerte.json",
    ]


def test_standard_json_pfad_nutzt_localappdata(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    assert json_speicher.json_datei_standaard(betriebssystem="nt") == (
        tmp_path / "MoWaTo" / "messwerte.json"
    )
