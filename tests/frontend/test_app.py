import json
from datetime import datetime

import pytest

from alarm import HARD, OK
from src.frontend.app import (
    KEINE_DATEN,
    MOCK_JETZT,
    baue_uebersicht,
    datenquelle_aus_umgebung,
    erstelle_app,
    formatiere_zeitpunkt,
    uhr_fuer,
)
from src.frontend.datenquelle import MockDatenquelle

# Feste "aktuelle Zeit" für alle Tests, damit sie immer gleich ausgehen.
JETZT = datetime(2026, 12, 10, 9, 5, 0)


def feste_uhr():
    """Attrappe für die Uhr: gibt immer JETZT zurück."""
    return JETZT


def messung(zeitpunkt="2026-12-10T09:00:00", festplatte_prozent=50.0):
    """Baut eine Messung, in der alle Werte im grünen Bereich liegen."""
    return {
        "zeitpunkt": zeitpunkt,
        "festplatte_prozent": festplatte_prozent,
        "prozessanzahl": 100,
        "cpu_prozent": 10.0,
        "ram_prozent": 20.0,
        "temperatur_grad": None,
    }


def client(rechnername, letzte_messung):
    """Baut einen Client so, wie hole_clients() ihn liefert."""
    return {
        "id": rechnername,
        "rechnername": rechnername,
        "betriebssystem": "Windows",
        "letzte_messung": letzte_messung,
    }


def baue_testclient(tmp_path, clients):
    """Legt Mock-Daten in tmp_path an und gibt den Test-Client von Flask zurück."""
    pfad = tmp_path / "mockdaten.json"
    pfad.write_text(json.dumps({"clients": clients}), encoding="utf-8")
    app = erstelle_app(MockDatenquelle(pfad), feste_uhr)
    return app.test_client()


# --- formatiere_zeitpunkt ---

def test_zeitpunkt_wird_deutsch_formatiert():
    assert formatiere_zeitpunkt(messung("2026-12-10T09:00:00")) == \
        "10.12.2026 09:00"


def test_ohne_messung_steht_keine_daten_da():
    assert formatiere_zeitpunkt(None) == KEINE_DATEN


# --- baue_uebersicht ---

def test_uebersicht_zeigt_rechnername_status_und_verbindung():
    zeilen = baue_uebersicht([client("pc-1", messung())], JETZT)

    assert zeilen == [{
        "rechnername": "pc-1",
        "betriebssystem": "Windows",
        "letzte_meldung": "10.12.2026 09:00",
        "status": OK,
        "verbindung": "online",
    }]


def test_uebersicht_zeigt_hardlimit_als_hard():
    letzte = messung(festplatte_prozent=95.5)

    zeilen = baue_uebersicht([client("pc-1", letzte)], JETZT)

    assert zeilen[0]["status"] == HARD


def test_uebersicht_client_ohne_messungen():
    zeilen = baue_uebersicht([client("pc-neu", None)], JETZT)

    assert zeilen[0]["letzte_meldung"] == KEINE_DATEN
    assert zeilen[0]["status"] == KEINE_DATEN
    assert zeilen[0]["verbindung"] == "offline"


def test_uebersicht_alte_messung_ist_offline():
    alte = messung("2026-12-10T03:00:00")

    zeilen = baue_uebersicht([client("pc-alt", alte)], JETZT)

    assert zeilen[0]["verbindung"] == "offline"


def test_uebersicht_ohne_clients_ist_leer():
    assert baue_uebersicht([], JETZT) == []


# --- Datenquelle und Uhr wählen ---

def test_ohne_umgebungsvariable_wird_mock_genommen(monkeypatch):
    monkeypatch.delenv("MOWATO_DATENQUELLE", raising=False)

    assert isinstance(datenquelle_aus_umgebung(), MockDatenquelle)


def test_unbekannte_datenquelle_ist_fehler(monkeypatch):
    monkeypatch.setenv("MOWATO_DATENQUELLE", "gibt-es-nicht")

    with pytest.raises(ValueError):
        datenquelle_aus_umgebung()


def test_mock_datenquelle_bekommt_feste_uhr():
    uhr = uhr_fuer(MockDatenquelle())

    assert uhr() == MOCK_JETZT


def test_andere_datenquelle_bekommt_echte_uhr():
    # Ein beliebiges Objekt steht hier für die spätere ApiDatenquelle.
    uhr = uhr_fuer(object())

    # == statt is: datetime.now ist bei jedem Zugriff ein neues Objekt,
    # das aber dieselbe Methode meint.
    assert uhr == datetime.now


# --- Die Seite im Browser (über den Test-Client von Flask) ---

def test_startseite_zeigt_alle_rechnernamen(tmp_path):
    clients = [
        {"id": "pc-1", "rechnername": "pc-1", "betriebssystem": "Windows",
         "messungen": [messung()]},
        {"id": "srv-1", "rechnername": "srv-1", "betriebssystem": "Linux",
         "messungen": []},
    ]

    antwort = baue_testclient(tmp_path, clients).get("/")

    assert antwort.status_code == 200
    html = antwort.get_data(as_text=True)
    assert "pc-1" in html
    assert "srv-1" in html
    assert KEINE_DATEN in html


def test_startseite_ohne_clients_zeigt_hinweis(tmp_path):
    antwort = baue_testclient(tmp_path, []).get("/")

    assert antwort.status_code == 200
    assert "Keine Clients vorhanden." in antwort.get_data(as_text=True)


def test_html_im_rechnernamen_wird_nicht_ausgefuehrt(tmp_path):
    clients = [{"id": "boese", "rechnername": "<script>alert(1)</script>",
                "betriebssystem": "Linux", "messungen": []}]

    html = baue_testclient(tmp_path, clients).get("/").get_data(as_text=True)

    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_startseite_mit_mitgelieferten_mockdaten():
    app = erstelle_app(MockDatenquelle(), feste_uhr)

    html = app.test_client().get("/").get_data(as_text=True)

    for eintrag in MockDatenquelle().hole_clients():
        assert eintrag["rechnername"] in html
