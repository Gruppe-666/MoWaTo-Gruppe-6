"""Tests für datenbank.py gegen eine echte PostgreSQL-Datenbank.

Fast alle Tests laufen nur, wenn die Umgebungsvariable
MOWATO_TEST_DATENBANK_URL gesetzt ist. Sonst überspringt pytest sie (Ausgabe
"s" statt "."). Sie sind mit @braucht_datenbank markiert.

ACHTUNG: Die Tests löschen vor jedem Test die Tabellen clients und messungen.
Nie die URL einer Datenbank mit echten Daten angeben! Wie man eine leere
Test-Datenbank mit Docker startet, steht in docs/Tests.md.
"""

import os
from datetime import datetime

import psycopg
import pytest

from src.backend.app import erstelle_app
from src.backend.datenbank import DatenbankNichtErreichbar, PostgresSpeicher
from src.backend.konfiguration import Konfiguration

TEST_URL = os.environ.get("MOWATO_TEST_DATENBANK_URL")

# Eine Markierung, die man über einen Test schreibt: Ohne Test-Datenbank
# wird er übersprungen.
braucht_datenbank = pytest.mark.skipif(
    not TEST_URL, reason="MOWATO_TEST_DATENBANK_URL ist nicht gesetzt")

# Auf Port 1 läuft nie eine Datenbank. Die Verbindung wird sofort abgelehnt.
URL_OHNE_DATENBANK = "postgresql://mowato:x@127.0.0.1:1/mowato"


def messung(zeitpunkt, cpu=35.0, client_id="pc-labor-01"):
    """Baut eine gültige Messung mit wählbarem Zeitpunkt und CPU-Wert."""
    return {
        "client_id": client_id,
        "rechnername": client_id,
        "betriebssystem": "Linux",
        "zeitpunkt": zeitpunkt,
        "festplatte_prozent": 72.5,
        "prozessanzahl": 180,
        "cpu_prozent": cpu,
        "ram_prozent": 61.2,
        "temperatur_grad": None,
    }


@pytest.fixture
def speicher():
    """Gibt einen Speicher mit leeren, frisch angelegten Tabellen zurück."""
    with psycopg.connect(TEST_URL) as verbindung:
        verbindung.execute("DROP TABLE IF EXISTS messungen, clients")
    speicher = PostgresSpeicher(TEST_URL)
    speicher.lege_tabellen_an()
    return speicher


@braucht_datenbank
def test_leere_datenbank_hat_keine_clients(speicher):
    assert speicher.hole_clients() == []


@braucht_datenbank
def test_tabellen_anlegen_darf_mehrfach_laufen(speicher):
    speicher.lege_tabellen_an()

    assert speicher.hole_clients() == []


@braucht_datenbank
def test_gespeicherte_messung_ist_im_verlauf(speicher):
    speicher.speichere_messung(messung("2026-12-10T09:00:00"))

    verlauf = speicher.hole_verlauf("pc-labor-01")

    assert verlauf == [{
        "zeitpunkt": "2026-12-10T09:00:00",
        "festplatte_prozent": 72.5,
        "prozessanzahl": 180,
        "cpu_prozent": 35.0,
        "ram_prozent": 61.2,
        "temperatur_grad": None,
    }]


@braucht_datenbank
def test_verlauf_ist_nach_zeit_sortiert(speicher):
    speicher.speichere_messung(messung("2026-12-10T09:05:00"))
    speicher.speichere_messung(messung("2026-12-10T08:55:00"))
    speicher.speichere_messung(messung("2026-12-10T09:00:00"))

    zeitpunkte = [m["zeitpunkt"] for m in speicher.hole_verlauf("pc-labor-01")]

    assert zeitpunkte == ["2026-12-10T08:55:00", "2026-12-10T09:00:00",
                          "2026-12-10T09:05:00"]


@braucht_datenbank
def test_clients_enthalten_nur_die_neueste_messung(speicher):
    speicher.speichere_messung(messung("2026-12-10T09:05:00", cpu=80.0))
    speicher.speichere_messung(messung("2026-12-10T08:55:00", cpu=10.0))

    clients = speicher.hole_clients()

    assert len(clients) == 1
    assert clients[0]["id"] == "pc-labor-01"
    assert clients[0]["betriebssystem"] == "Linux"
    assert clients[0]["letzte_messung"]["cpu_prozent"] == 80.0


@braucht_datenbank
def test_geaenderter_rechnername_wird_aktualisiert(speicher):
    speicher.speichere_messung(messung("2026-12-10T09:00:00"))
    neu = messung("2026-12-10T09:05:00")
    neu["rechnername"] = "pc-labor-01-neu"
    speicher.speichere_messung(neu)

    clients = speicher.hole_clients()

    assert len(clients) == 1
    assert clients[0]["rechnername"] == "pc-labor-01-neu"


@braucht_datenbank
def test_unbekannter_client_ist_keyerror(speicher):
    with pytest.raises(KeyError):
        speicher.hole_verlauf("gibt-es-nicht")


@braucht_datenbank
def test_client_ohne_messung_hat_letzte_messung_none(speicher):
    with psycopg.connect(TEST_URL) as verbindung:
        verbindung.execute(
            "INSERT INTO clients VALUES ('leer', 'leer', 'Linux')")

    assert speicher.hole_clients()[0]["letzte_messung"] is None
    assert speicher.hole_verlauf("leer") == []


@braucht_datenbank
def test_messung_kommt_ueber_die_api_in_die_datenbank(speicher):
    # Integrationstest: Flask-App und echte Datenbank zusammen.
    konfiguration = Konfiguration(
        datenbank_url=TEST_URL, client_schluessel="client-0123456789abcdef",
        lese_schluessel="lese-0123456789abcdef")
    client = erstelle_app(speicher, konfiguration).test_client()

    antwort = client.post(
        "/messwerte", json=messung("2026-12-10T09:00:00"),
        headers={"Authorization": "Bearer client-0123456789abcdef"})
    verlauf = client.get(
        "/clients/pc-labor-01/messungen",
        headers={"Authorization": "Bearer lese-0123456789abcdef"}).get_json()

    assert antwort.status_code == 201
    assert verlauf[0]["zeitpunkt"] == "2026-12-10T09:00:00"


@braucht_datenbank
def test_test_datenbank_ist_erreichbar(speicher):
    assert speicher.ist_erreichbar()


@braucht_datenbank
def test_alte_messungen_werden_geloescht_neue_bleiben(speicher):
    speicher.speichere_messung(messung("2026-11-01T12:00:00"))  # 44 Tage alt
    speicher.speichere_messung(messung("2026-11-15T12:00:00"))  # genau 30 Tage
    speicher.speichere_messung(messung("2026-12-14T12:00:00"))  # 1 Tag alt

    geloescht = speicher.loesche_alte_messungen(
        30, jetzt=datetime(2026, 12, 15, 12, 0, 0))

    zeitpunkte = [m["zeitpunkt"] for m in speicher.hole_verlauf("pc-labor-01")]
    assert geloescht == 1
    # Genau 30 Tage alt ist noch nicht "älter als 30 Tage" und bleibt.
    assert zeitpunkte == ["2026-11-15T12:00:00", "2026-12-14T12:00:00"]


@braucht_datenbank
def test_client_bleibt_wenn_seine_messungen_geloescht_werden(speicher):
    speicher.speichere_messung(messung("2026-01-01T12:00:00"))

    speicher.loesche_alte_messungen(30, jetzt=datetime(2026, 12, 15))

    assert speicher.hole_clients()[0]["letzte_messung"] is None


# --- ohne Datenbank: diese Tests laufen immer -----------------------------

def test_nicht_erreichbare_datenbank_meldet_false():
    assert not PostgresSpeicher(URL_OHNE_DATENBANK).ist_erreichbar()


def test_nicht_erreichbare_datenbank_wirft_eigenen_fehler():
    with pytest.raises(DatenbankNichtErreichbar):
        PostgresSpeicher(URL_OHNE_DATENBANK).hole_clients()
