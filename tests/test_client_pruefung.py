"""Tests für src/client/pruefung.py.

Nicht test_pruefung.py: Den Namen hat schon tests/backend/ (docs/Tests.md).
"""

from src.client.alarm import HARD, OK, SOFT
from src.client.pruefung import grenzwerte_pruefen

GRENZWERTE = {
    "cpu_prozent": {"softlimit": 80, "hardlimit": 95},
    "ram_prozent": {"softlimit": 80, "hardlimit": 95},
    "temperatur_grad": {"softlimit": 80, "hardlimit": 90},
}


def test_jeder_messwert_bekommt_seine_stufe(tmp_path):
    nachricht = {"cpu_prozent": 50.0, "ram_prozent": 85.0, "temperatur_grad": 99.0}

    stufen = grenzwerte_pruefen(nachricht, GRENZWERTE, tmp_path / "alarm.log")

    assert stufen == {"cpu_prozent": OK, "ram_prozent": SOFT, "temperatur_grad": HARD}
    log = (tmp_path / "alarm.log").read_text(encoding="utf-8")
    assert "RAM-Auslastung" in log
    assert "CPU-Temperatur" in log


def test_fehlende_temperatur_wird_uebersprungen(tmp_path):
    nachricht = {"cpu_prozent": 10.0, "ram_prozent": 10.0, "temperatur_grad": None}

    stufen = grenzwerte_pruefen(nachricht, GRENZWERTE, tmp_path / "alarm.log")

    assert "temperatur_grad" not in stufen


def test_mail_nur_beim_hardlimit(tmp_path):
    gesendet = []
    nachricht = {"cpu_prozent": 99.0, "ram_prozent": 85.0, "temperatur_grad": None}

    grenzwerte_pruefen(nachricht, GRENZWERTE, tmp_path / "alarm.log",
                       mail_einstellungen={"empfaenger": "admin@test.local"},
                       mail_sender=lambda meldung, einstellungen: gesendet.append(meldung))

    assert len(gesendet) == 1
    assert "CPU-Auslastung" in gesendet[0]
