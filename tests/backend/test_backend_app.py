"""Tests für die Endpunkte in src/backend/app.py.

Der Dateiname ist nicht test_app.py, weil es tests/frontend/test_app.py schon
gibt. Warum das stört, steht in docs/Tests.md.
"""

import logging

import pytest

from src.backend.app import erstelle_app
from src.backend.datenbank import DatenbankNichtErreichbar
from src.backend.konfiguration import Konfiguration

CLIENT_SCHLUESSEL = "client-schluessel-0123456789"
LESE_SCHLUESSEL = "lese-schluessel-0123456789"

# Fertige Header für die Anfragen im Test.
ALS_CLIENT = {"Authorization": f"Bearer {CLIENT_SCHLUESSEL}"}
ALS_FRONTEND = {"Authorization": f"Bearer {LESE_SCHLUESSEL}"}


class FalscherSpeicher:
    """Attrappe für PostgresSpeicher: hält alles nur in einer Liste."""

    def __init__(self):
        self.messungen = []
        self.erreichbar = True

    def ist_erreichbar(self):
        return self.erreichbar

    def speichere_messung(self, messung):
        self.messungen.append(messung)

    def hole_clients(self):
        return [{"id": m["client_id"], "rechnername": m["rechnername"],
                 "betriebssystem": m["betriebssystem"],
                 "letzte_messung": None} for m in self.messungen]

    def hole_verlauf(self, client_id):
        if client_id != "pc-labor-01":
            raise KeyError(client_id)
        return [{"zeitpunkt": "2026-12-10T09:00:00"}]


class KaputterSpeicher:
    """Attrappe für eine Datenbank, die nicht erreichbar ist oder abstürzt."""

    def __init__(self, fehler):
        self.fehler = fehler

    def ist_erreichbar(self):
        return False

    def speichere_messung(self, messung):
        raise self.fehler

    def hole_clients(self):
        raise self.fehler


@pytest.fixture
def speicher():
    return FalscherSpeicher()


@pytest.fixture
def konfiguration():
    return Konfiguration(datenbank_url="postgresql://test.local/x",
                         client_schluessel=CLIENT_SCHLUESSEL,
                         lese_schluessel=LESE_SCHLUESSEL)


@pytest.fixture
def client(speicher, konfiguration):
    # test_client() schickt Anfragen direkt an die App, ohne echten Server.
    return erstelle_app(speicher, konfiguration).test_client()


def client_mit(speicher, konfiguration):
    """Baut einen Test-Client mit einem anderen Speicher."""
    return erstelle_app(speicher, konfiguration).test_client()


# --- /status --------------------------------------------------------------

def test_status_antwortet_ohne_anmeldung_mit_ok(client):
    antwort = client.get("/status")

    assert antwort.status_code == 200
    assert antwort.get_json()["status"] == "OK"


def test_status_meldet_503_wenn_datenbank_weg_ist(client, speicher):
    speicher.erreichbar = False

    antwort = client.get("/status")

    assert antwort.status_code == 503
    assert antwort.get_json()["status"] == "FEHLER"


# --- POST /messwerte ------------------------------------------------------

def test_gueltige_messung_wird_gespeichert(client, speicher, messung):
    antwort = client.post("/messwerte", json=messung, headers=ALS_CLIENT)

    assert antwort.status_code == 201
    assert speicher.messungen == [messung]


def test_ungueltige_messung_wird_abgelehnt_und_nicht_gespeichert(
        client, speicher, messung):
    antwort = client.post("/messwerte", json=messung | {"cpu_prozent": 200},
                          headers=ALS_CLIENT)

    assert antwort.status_code == 400
    assert antwort.get_json()["fehler"] == [
        "cpu_prozent muss eine Zahl von 0 bis 100 sein."]
    assert speicher.messungen == []


def test_kaputtes_json_wird_abgelehnt(client, speicher):
    antwort = client.post("/messwerte", data="{kein json",
                          content_type="application/json", headers=ALS_CLIENT)

    assert antwort.status_code == 400
    assert "kein gültiges JSON" in antwort.get_json()["fehler"][0]
    assert speicher.messungen == []


def test_messung_ohne_anmeldung_wird_abgelehnt(client, speicher, messung):
    antwort = client.post("/messwerte", json=messung)

    assert antwort.status_code == 401
    assert "Anmeldung fehlt" in antwort.get_json()["fehler"][0]
    assert speicher.messungen == []


def test_messung_mit_falschem_schluessel_wird_abgelehnt(
        client, speicher, messung):
    antwort = client.post("/messwerte", json=messung,
                          headers={"Authorization": "Bearer falsch"})

    assert antwort.status_code == 401
    assert speicher.messungen == []


def test_lese_schluessel_darf_keine_messungen_schicken(
        client, speicher, messung):
    antwort = client.post("/messwerte", json=messung, headers=ALS_FRONTEND)

    assert antwort.status_code == 401
    assert speicher.messungen == []


# --- GET /clients und /clients/<id>/messungen -----------------------------

def test_clients_liefert_daten_des_speichers(client, messung):
    client.post("/messwerte", json=messung, headers=ALS_CLIENT)

    antwort = client.get("/clients", headers=ALS_FRONTEND)

    assert antwort.status_code == 200
    assert antwort.get_json()[0]["id"] == "pc-labor-01"


def test_clients_ohne_anmeldung_wird_abgelehnt(client):
    assert client.get("/clients").status_code == 401


def test_client_schluessel_darf_nicht_lesen(client):
    assert client.get("/clients", headers=ALS_CLIENT).status_code == 401


def test_messungen_eines_bekannten_clients(client):
    antwort = client.get("/clients/pc-labor-01/messungen", headers=ALS_FRONTEND)

    assert antwort.status_code == 200
    assert antwort.get_json() == [{"zeitpunkt": "2026-12-10T09:00:00"}]


def test_messungen_eines_unbekannten_clients_ist_404(client):
    antwort = client.get("/clients/gibt-es-nicht/messungen",
                         headers=ALS_FRONTEND)

    assert antwort.status_code == 404
    assert "gibt-es-nicht" in antwort.get_json()["fehler"][0]


def test_messungen_ohne_anmeldung_wird_abgelehnt(client):
    assert client.get("/clients/pc-labor-01/messungen").status_code == 401


# --- Fehler werden als JSON beantwortet -----------------------------------

def test_unbekannte_adresse_ist_404_als_json(client):
    antwort = client.get("/gibt-es-nicht")

    assert antwort.status_code == 404
    assert "fehler" in antwort.get_json()


def test_falsche_methode_ist_405_als_json(client):
    antwort = client.delete("/messwerte", headers=ALS_CLIENT)

    assert antwort.status_code == 405
    assert "fehler" in antwort.get_json()


def test_datenbank_weg_beim_speichern_ist_503(konfiguration, messung):
    speicher = KaputterSpeicher(DatenbankNichtErreichbar("Verbindung weg"))
    client = client_mit(speicher, konfiguration)

    antwort = client.post("/messwerte", json=messung, headers=ALS_CLIENT)

    assert antwort.status_code == 503
    # Der genaue Grund ("Verbindung weg") gehört ins Log, nicht zum Client.
    assert antwort.get_json() == {
        "fehler": ["Datenbank zurzeit nicht erreichbar."]}


def test_unerwarteter_fehler_ist_500_und_steht_im_log(
        konfiguration, caplog):
    speicher = KaputterSpeicher(RuntimeError("Programmierfehler"))
    client = client_mit(speicher, konfiguration)

    # caplog sammelt die Log-Meldungen, damit der Test sie prüfen kann.
    with caplog.at_level(logging.ERROR, logger="mowato.backend"):
        antwort = client.get("/clients", headers=ALS_FRONTEND)

    assert antwort.status_code == 500
    assert antwort.get_json() == {"fehler": ["Interner Fehler im Backend."]}
    assert "Programmierfehler" in caplog.text
