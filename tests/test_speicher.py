"""Tests für src/client/speicher.py."""

import json

from src.client import speicher


def test_json_wird_geschrieben_ohne_temporaere_dateien(tmp_path):
    datei = tmp_path / "neu" / "messwerte.json"

    speicher.json_atomar_schreiben({"wert": "ä"}, datei)
    speicher.json_atomar_schreiben({"wert": 2}, datei)

    assert json.loads(datei.read_text(encoding="utf-8")) == {"wert": 2}
    assert [d.name for d in datei.parent.iterdir()] == ["messwerte.json"]


def test_puffer_liefert_die_aelteste_messung_zuerst(tmp_path):
    for nummer in range(3):
        speicher.messung_puffern({"nummer": nummer}, tmp_path)

    dateien = speicher.gepufferte_dateien(tmp_path)

    inhalte = [json.loads(d.read_text(encoding="utf-8"))["nummer"] for d in dateien]
    assert inhalte == [0, 1, 2]


def test_leerer_oder_fehlender_puffer(tmp_path):
    assert speicher.gepufferte_dateien(tmp_path / "gibt-es-nicht") == []


def test_zu_voller_puffer_loescht_die_aeltesten(tmp_path):
    for nummer in range(5):
        speicher.messung_puffern({"nummer": nummer}, tmp_path)

    speicher.puffer_begrenzen(tmp_path, hoechstanzahl=2)

    dateien = speicher.gepufferte_dateien(tmp_path)
    inhalte = [json.loads(d.read_text(encoding="utf-8"))["nummer"] for d in dateien]
    assert inhalte == [3, 4]
