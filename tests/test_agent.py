"""Tests für src/client/agent.py (Kommandozeile und Ablauf eines Laufs)."""

import json

import pytest

from src.client import agent, versand


@pytest.fixture
def pfade_agent(tmp_path):
    """Alle Dateien des Agenten in einem Testordner."""
    return agent.pfade_bauen(tmp_path)


@pytest.fixture
def einstellungen():
    """Einstellungen wie aus config.json."""
    return {
        "backend_url": "http://backend.test.local:5001",
        "client_schluessel": "client-schluessel-0123456789",
        "client_id": "pc-labor-01",
        "prozesslimit": 5,
        "grenzwerte": {"ram_prozent": {"softlimit": 50, "hardlimit": 95}},
        "mail": None,
    }


def test_ein_lauf_speichert_prueft_und_sendet(
        einstellungen, pfade_agent, beispiel_messwerte):
    gesendet = []

    ergebnis = agent.ein_lauf(
        einstellungen, pfade_agent,
        messen=lambda prozesslimit: beispiel_messwerte,
        sender=lambda nachricht, url, schluessel: gesendet.append(nachricht))

    assert ergebnis == versand.GESENDET
    assert gesendet[0]["client_id"] == "pc-labor-01"
    gespeichert = json.loads(pfade_agent["messwerte"].read_text(encoding="utf-8"))
    assert gespeichert == gesendet[0]
    # RAM liegt bei 62.5 % und damit über dem Softlimit 50.
    assert "RAM-Auslastung" in pfade_agent["alarm_log"].read_text(encoding="utf-8")


def test_exit_code_ist_1_wenn_gepuffert(einstellungen, pfade_agent, beispiel_messwerte):
    def offline(nachricht, url, schluessel):
        raise OSError("Verbindung abgelehnt")

    exit_code = agent.laeufe_ausfuehren(
        einstellungen, pfade_agent,
        messen=lambda prozesslimit: beispiel_messwerte, sender=offline)

    assert exit_code == 1


def test_fehler_beim_messen_ergibt_exit_code_2_und_steht_im_log(
        einstellungen, pfade_agent, caplog):
    def kaputt(prozesslimit):
        raise RuntimeError("Sensor kaputt")

    exit_code = agent.laeufe_ausfuehren(einstellungen, pfade_agent, messen=kaputt)

    assert exit_code == 2
    assert "Sensor kaputt" in caplog.text


def test_mit_intervall_mehrere_laeufe(
        monkeypatch, einstellungen, pfade_agent, beispiel_messwerte):
    pausen = []
    monkeypatch.setattr(agent.time, "sleep", pausen.append)
    gesendet = []

    agent.laeufe_ausfuehren(
        einstellungen, pfade_agent, intervall=60, durchlaeufe=3,
        messen=lambda prozesslimit: beispiel_messwerte,
        sender=lambda nachricht, url, schluessel: gesendet.append(nachricht))

    assert len(gesendet) == 3
    assert pausen == [60, 60]


@pytest.mark.parametrize("argumente", [
    ["lauf", "--intervall", "0"],
    ["lauf", "--durchlaeufe", "2"],
    ["autostart", "anschalten"],
    [],
])
def test_ungueltige_parameter(argumente):
    with pytest.raises(SystemExit):
        agent.parameter_lesen(argumente)


def test_befehl_konfiguration_legt_datei_an(tmp_path, capsys):
    assert agent.main(["--datenordner", str(tmp_path), "konfiguration"]) == 0

    assert (tmp_path / "config.json").exists()
    assert "Neu angelegt" in capsys.readouterr().out


def test_befehl_messen_json_zeigt_die_nachricht(
        monkeypatch, tmp_path, capsys, beispiel_messwerte):
    monkeypatch.setattr(agent.messung, "alles_messen",
                        lambda prozesslimit: beispiel_messwerte)

    agent.main(["--datenordner", str(tmp_path), "messen", "--json"])

    ausgabe = json.loads(capsys.readouterr().out)
    assert ausgabe["festplatte_prozent"] == 85.0


def test_fehler_in_config_json_steht_im_log(tmp_path):
    (tmp_path / "config.json").write_text("{ kaputt", encoding="utf-8")

    exit_code = agent.main(["--datenordner", str(tmp_path), "lauf"])

    assert exit_code == 2
    log = (tmp_path / "logs" / "agent.log").read_text(encoding="utf-8")
    assert "Fehler in der Konfiguration" in log
