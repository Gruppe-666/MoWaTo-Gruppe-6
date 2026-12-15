import json

import pytest

from src.frontend.datenquelle import (
    ApiDatenquelle,
    BackendFehler,
    MockDatenquelle,
    hole_json_per_http,
)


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


# --- ApiDatenquelle -------------------------------------------------------

class FalschesBackend:
    """Attrappe für hole_json_per_http: antwortet je URL mit festen Daten."""

    def __init__(self, antworten):
        # antworten: {"/clients": (200, [...]), ...}
        self.antworten = antworten
        self.anfragen = []

    def __call__(self, url, schluessel):
        # __call__ macht das Objekt aufrufbar wie eine Funktion. So kann es
        # sich merken, welche URLs abgefragt wurden.
        self.anfragen.append((url, schluessel))
        pfad = url.removeprefix("http://backend.test")
        return self.antworten[pfad]


def test_api_hole_clients_gibt_die_antwort_des_backends_zurueck():
    clients = [{"id": "pc-1", "letzte_messung": None}]
    backend = FalschesBackend({"/clients": (200, clients)})
    quelle = ApiDatenquelle("http://backend.test", "lese-schluessel", backend)

    assert quelle.hole_clients() == clients
    assert backend.anfragen == [("http://backend.test/clients",
                                 "lese-schluessel")]


def test_api_schraegstrich_am_ende_der_adresse_stoert_nicht():
    backend = FalschesBackend({"/clients": (200, [])})
    quelle = ApiDatenquelle("http://backend.test/", "s", backend)

    quelle.hole_clients()

    assert backend.anfragen[0][0] == "http://backend.test/clients"


def test_api_hole_verlauf_gibt_messungen_zurueck():
    verlauf = [messung("2026-12-10T09:00:00")]
    backend = FalschesBackend({"/clients/pc-1/messungen": (200, verlauf)})
    quelle = ApiDatenquelle("http://backend.test", "s", backend)

    assert quelle.hole_verlauf("pc-1") == verlauf


def test_api_client_id_wird_fuer_die_url_kodiert():
    backend = FalschesBackend({"/clients/pc%201%2Fa/messungen": (200, [])})
    quelle = ApiDatenquelle("http://backend.test", "s", backend)

    assert quelle.hole_verlauf("pc 1/a") == []


def test_api_unbekannter_client_ist_keyerror_wie_bei_mock():
    backend = FalschesBackend({"/clients/weg/messungen": (404, None)})
    quelle = ApiDatenquelle("http://backend.test", "s", backend)

    with pytest.raises(KeyError):
        quelle.hole_verlauf("weg")


def test_api_falscher_schluessel_ist_backendfehler():
    backend = FalschesBackend({"/clients": (401, None)})
    quelle = ApiDatenquelle("http://backend.test", "falsch", backend)

    with pytest.raises(BackendFehler, match="401"):
        quelle.hole_clients()


def test_api_backend_ohne_datenbank_ist_backendfehler():
    backend = FalschesBackend({"/clients/pc-1/messungen": (503, None)})
    quelle = ApiDatenquelle("http://backend.test", "s", backend)

    with pytest.raises(BackendFehler, match="503"):
        quelle.hole_verlauf("pc-1")


def test_nicht_laufendes_backend_ist_backendfehler():
    # Auf Port 1 läuft nie ein Server. Die Verbindung wird sofort abgelehnt.
    with pytest.raises(BackendFehler, match="nicht erreichbar"):
        hole_json_per_http("http://127.0.0.1:1/clients", "s")
