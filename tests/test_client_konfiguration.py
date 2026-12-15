"""Tests für src/client/konfiguration.py.

Nicht test_konfiguration.py: Den Namen hat schon tests/backend/ (docs/Tests.md).
"""

import json
import socket

import pytest

from src.client import konfiguration


def test_ohne_datei_gelten_die_standardwerte(tmp_path):
    ergebnis = konfiguration.konfiguration_laden(tmp_path / "config.json")
    assert ergebnis == konfiguration.STANDARD_KONFIGURATION


def test_eigene_werte_ueberschreiben_nur_was_drinsteht(tmp_path):
    datei = tmp_path / "config.json"
    datei.write_text(json.dumps({
        "backend_url": "http://backend.test.local:5001",
        "grenzwerte": {"cpu_prozent": {"softlimit": 50, "hardlimit": 60}},
    }), encoding="utf-8")

    ergebnis = konfiguration.konfiguration_laden(datei)

    assert ergebnis["backend_url"] == "http://backend.test.local:5001"
    assert ergebnis["grenzwerte"]["cpu_prozent"] == {"softlimit": 50, "hardlimit": 60}
    # Nicht genannte Grenzwerte bleiben erhalten.
    assert ergebnis["grenzwerte"]["ram_prozent"] == {"softlimit": 80, "hardlimit": 95}
    # Die Standardwerte selbst dürfen sich dabei nicht ändern.
    assert konfiguration.STANDARD_GRENZWERTE["cpu_prozent"]["softlimit"] == 80


def test_kaputtes_json_gibt_verstaendlichen_fehler(tmp_path):
    datei = tmp_path / "config.json"
    datei.write_text("{ kein json", encoding="utf-8")
    with pytest.raises(ValueError, match="kein gültiges JSON"):
        konfiguration.konfiguration_laden(datei)


def test_tippfehler_im_namen_wird_gemeldet(tmp_path):
    datei = tmp_path / "config.json"
    datei.write_text(json.dumps({"backend_ulr": "x"}), encoding="utf-8")
    with pytest.raises(ValueError, match="backend_ulr"):
        konfiguration.konfiguration_laden(datei)


def test_client_id_ist_ohne_angabe_der_rechnername():
    einstellungen = {"client_id": None}
    assert konfiguration.client_id_ermitteln(einstellungen) == socket.gethostname()
    einstellungen = {"client_id": "pc-labor-01"}
    assert konfiguration.client_id_ermitteln(einstellungen) == "pc-labor-01"


def test_beispiel_wird_nur_angelegt_wenn_es_fehlt(tmp_path):
    datei = tmp_path / "MoWaTo" / "config.json"

    assert konfiguration.beispiel_konfiguration_schreiben(datei) is True
    assert konfiguration.konfiguration_laden(datei) == konfiguration.STANDARD_KONFIGURATION
    assert konfiguration.beispiel_konfiguration_schreiben(datei) is False


def test_softlimit_ueber_hardlimit_faellt_beim_laden_auf(tmp_path):
    datei = tmp_path / "config.json"
    datei.write_text(json.dumps({
        "grenzwerte": {"cpu_prozent": {"softlimit": 95, "hardlimit": 80}},
    }), encoding="utf-8")
    with pytest.raises(ValueError, match="cpu_prozent"):
        konfiguration.konfiguration_laden(datei)
