import json

import pytest

import lokal_starten


def test_schluessel_ist_lang_genug_fuer_das_backend():
    # Das Backend verlangt mindestens 16 Zeichen.
    assert len(lokal_starten.erzeuge_schluessel()) >= 16


def test_schluessel_ist_jedes_mal_anders():
    assert lokal_starten.erzeuge_schluessel() != lokal_starten.erzeuge_schluessel()


def test_backend_bekommt_datenbank_schluessel_und_eigenen_port():
    umgebung = lokal_starten.backend_umgebung({}, "c" * 32, "l" * 32)

    assert umgebung["MOWATO_DATENBANK_URL"].endswith(":55433/mowato")
    assert umgebung["MOWATO_CLIENT_SCHLUESSEL"] == "c" * 32
    assert umgebung["MOWATO_LESE_SCHLUESSEL"] == "l" * 32
    assert umgebung["MOWATO_PORT"] == "5001"


def test_port_aus_dem_terminal_wird_ueberschrieben():
    # Sonst würden Backend und Frontend denselben Port nehmen.
    basis = {"MOWATO_PORT": "8080", "PATH": "/usr/bin"}

    backend = lokal_starten.backend_umgebung(basis, "c" * 32, "l" * 32)
    frontend = lokal_starten.frontend_umgebung(basis, "l" * 32, nur_mock=False)

    assert backend["MOWATO_PORT"] == "5001"
    assert frontend["MOWATO_PORT"] == "5000"
    assert backend["PATH"] == "/usr/bin"


def test_basis_umgebung_bleibt_unveraendert():
    basis = {"PATH": "/usr/bin"}

    lokal_starten.backend_umgebung(basis, "c" * 32, "l" * 32)

    assert basis == {"PATH": "/usr/bin"}


def test_frontend_fragt_das_backend_mit_dem_leseschluessel():
    umgebung = lokal_starten.frontend_umgebung({}, "l" * 32, nur_mock=False)

    assert umgebung["MOWATO_DATENQUELLE"] == "api"
    assert umgebung["MOWATO_BACKEND_URL"] == "http://127.0.0.1:5001"
    assert umgebung["MOWATO_LESE_SCHLUESSEL"] == "l" * 32


def test_frontend_mit_mock_braucht_kein_backend():
    umgebung = lokal_starten.frontend_umgebung({}, "", nur_mock=True)

    assert umgebung["MOWATO_DATENQUELLE"] == "mock"
    assert "MOWATO_BACKEND_URL" not in umgebung


def test_agent_konfiguration_wird_angelegt(tmp_path):
    datei = lokal_starten.agent_konfiguration_schreiben(tmp_path / "agent",
                                                       "c" * 32)

    einstellungen = json.loads(datei.read_text(encoding="utf-8"))
    assert einstellungen == {"backend_url": "http://127.0.0.1:5001",
                             "client_schluessel": "c" * 32}


def test_agent_konfiguration_behaelt_eigene_eintraege(tmp_path):
    datei = tmp_path / "config.json"
    datei.write_text(json.dumps({"prozesslimit": 3,
                                 "client_schluessel": "alt"}),
                     encoding="utf-8")

    lokal_starten.agent_konfiguration_schreiben(tmp_path, "neu" * 8)

    einstellungen = json.loads(datei.read_text(encoding="utf-8"))
    assert einstellungen["prozesslimit"] == 3
    assert einstellungen["client_schluessel"] == "neu" * 8


def test_standardwerte_der_parameter():
    parameter = lokal_starten.parameter_lesen([])

    assert parameter.nur_mock is False
    assert parameter.intervall == 10


def test_intervall_null_ist_fehler():
    # parser.error() beendet das Programm mit SystemExit.
    with pytest.raises(SystemExit):
        lokal_starten.parameter_lesen(["--intervall", "0"])
