import json

import pytest

from src.frontend.datenquelle import MockDatenquelle


def schreibe_mockdatei(tmp_path, clients):
    """Legt eine Mock-Datei in tmp_path an und gibt ihren Pfad zurück."""
    pfad = tmp_path / "mockdaten.json"
    pfad.write_text(json.dumps({"clients": clients}), encoding="utf-8")
    return pfad


def messung(zeitpunkt, festplatte_prozent=50.0):
    """Baut eine Messung mit festen Werten, nur Zeitpunkt und Platte wählbar."""
    return {
        "zeitpunkt": zeitpunkt,
        "festplatte_prozent": festplatte_prozent,
        "prozessanzahl": 100,
        "cpu_prozent": 10.0,
        "ram_prozent": 20.0,
        "temperatur_grad": None,
    }


def test_hole_clients_liefert_letzte_messung(tmp_path):
    pfad = schreibe_mockdatei(tmp_path, [{
        "id": "pc-1",
        "rechnername": "pc-1",
        "betriebssystem": "Windows",
        "messungen": [
            messung("2026-12-10T09:00:00", 60.0),
            messung("2026-12-10T09:05:00", 65.0),
        ],
    }])

    clients = MockDatenquelle(pfad).hole_clients()

    assert len(clients) == 1
    assert clients[0]["rechnername"] == "pc-1"
    assert clients[0]["betriebssystem"] == "Windows"
    assert clients[0]["letzte_messung"]["festplatte_prozent"] == 65.0


def test_letzte_messung_ist_die_neueste_auch_bei_falscher_reihenfolge(tmp_path):
    pfad = schreibe_mockdatei(tmp_path, [{
        "id": "pc-1",
        "rechnername": "pc-1",
        "betriebssystem": "Windows",
        "messungen": [
            messung("2026-12-10T09:05:00", 65.0),
            messung("2026-12-10T09:00:00", 60.0),
        ],
    }])

    clients = MockDatenquelle(pfad).hole_clients()

    assert clients[0]["letzte_messung"]["zeitpunkt"] == "2026-12-10T09:05:00"


def test_client_ohne_messungen_hat_keine_letzte_messung(tmp_path):
    pfad = schreibe_mockdatei(tmp_path, [{
        "id": "pc-neu",
        "rechnername": "pc-neu",
        "betriebssystem": "Linux",
        "messungen": [],
    }])

    clients = MockDatenquelle(pfad).hole_clients()

    assert clients[0]["letzte_messung"] is None


def test_hole_verlauf_liefert_messungen_nach_zeit_sortiert(tmp_path):
    pfad = schreibe_mockdatei(tmp_path, [{
        "id": "pc-1",
        "rechnername": "pc-1",
        "betriebssystem": "Windows",
        "messungen": [
            messung("2026-12-10T09:10:00"),
            messung("2026-12-10T09:00:00"),
            messung("2026-12-10T09:05:00"),
        ],
    }])

    verlauf = MockDatenquelle(pfad).hole_verlauf("pc-1")

    zeitpunkte = [eintrag["zeitpunkt"] for eintrag in verlauf]
    assert zeitpunkte == [
        "2026-12-10T09:00:00",
        "2026-12-10T09:05:00",
        "2026-12-10T09:10:00",
    ]


def test_hole_verlauf_fuer_client_ohne_messungen_ist_leer(tmp_path):
    pfad = schreibe_mockdatei(tmp_path, [{
        "id": "pc-neu",
        "rechnername": "pc-neu",
        "betriebssystem": "Linux",
        "messungen": [],
    }])

    assert MockDatenquelle(pfad).hole_verlauf("pc-neu") == []


def test_hole_verlauf_mit_unbekannter_id_wirft_keyerror(tmp_path):
    pfad = schreibe_mockdatei(tmp_path, [])

    with pytest.raises(KeyError):
        MockDatenquelle(pfad).hole_verlauf("gibt-es-nicht")


def test_mitgelieferte_mockdaten_lassen_sich_lesen():
    clients = MockDatenquelle().hole_clients()

    ids = [client["id"] for client in clients]
    assert len(ids) == len(set(ids)), "Client-IDs müssen eindeutig sein"
    assert len(clients) >= 7
