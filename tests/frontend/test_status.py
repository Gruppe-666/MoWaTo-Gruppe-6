from datetime import datetime, timedelta

from src.client.alarm import HARD, OK, SOFT
from src.frontend.datenquelle import MockDatenquelle
from src.frontend.status import (
    KEINE_DATEN,
    OFFLINE,
    anzeige_stufe,
    ist_offline,
    probleme_der_messung,
    status_der_messung,
    status_des_clients,
)

# Feste "aktuelle Zeit" für alle Tests, damit sie immer gleich ausgehen.
JETZT = datetime(2026, 12, 10, 9, 5, 0)


def messung(zeitpunkt="2026-12-10T09:00:00", festplatte_prozent=50.0,
            prozessanzahl=100, cpu_prozent=10.0, ram_prozent=20.0,
            temperatur_grad=None):
    """Baut eine Messung, in der alle Werte im grünen Bereich liegen."""
    return {
        "zeitpunkt": zeitpunkt,
        "festplatte_prozent": festplatte_prozent,
        "prozessanzahl": prozessanzahl,
        "cpu_prozent": cpu_prozent,
        "ram_prozent": ram_prozent,
        "temperatur_grad": temperatur_grad,
    }


# --- status_der_messung ---

def test_alle_werte_im_gruenen_bereich_sind_ok():
    stufen = status_der_messung(messung())

    assert stufen == {
        "festplatte_prozent": OK,
        "prozessanzahl": OK,
        "cpu_prozent": OK,
        "ram_prozent": OK,
    }


def test_festplatte_genau_auf_softlimit_ist_noch_ok():
    stufen = status_der_messung(messung(festplatte_prozent=80.0))

    assert stufen["festplatte_prozent"] == OK


def test_festplatte_knapp_ueber_softlimit_ist_soft():
    stufen = status_der_messung(messung(festplatte_prozent=80.1))

    assert stufen["festplatte_prozent"] == SOFT


def test_festplatte_genau_auf_hardlimit_ist_noch_soft():
    stufen = status_der_messung(messung(festplatte_prozent=90.0))

    assert stufen["festplatte_prozent"] == SOFT


def test_festplatte_ueber_hardlimit_ist_hard():
    stufen = status_der_messung(messung(festplatte_prozent=95.5))

    assert stufen["festplatte_prozent"] == HARD


def test_fehlender_wert_wird_uebersprungen():
    stufen = status_der_messung(messung(cpu_prozent=None))

    assert "cpu_prozent" not in stufen
    assert stufen["festplatte_prozent"] == OK


def test_temperatur_wird_nicht_bewertet():
    stufen = status_der_messung(messung(temperatur_grad=99.0))

    assert "temperatur_grad" not in stufen


def test_eigene_grenzwerte_koennen_uebergeben_werden():
    grenzwerte = {"festplatte_prozent": {"softlimit": 10, "hardlimit": 20}}

    stufen = status_der_messung(messung(festplatte_prozent=50.0), grenzwerte)

    assert stufen == {"festplatte_prozent": HARD}


# --- status_des_clients ---

def test_client_status_ist_ok_wenn_alles_ok_ist():
    assert status_des_clients(messung()) == OK


def test_client_status_ist_die_schlechteste_stufe():
    letzte = messung(ram_prozent=88.0, festplatte_prozent=95.5)

    assert status_des_clients(letzte) == HARD


def test_client_status_ist_soft_wenn_ein_wert_soft_ist():
    assert status_des_clients(messung(ram_prozent=88.0)) == SOFT


def test_client_ohne_messung_hat_keinen_status():
    assert status_des_clients(None) is None


def test_client_ohne_bewertbare_werte_ist_ok():
    letzte = messung(festplatte_prozent=None, prozessanzahl=None,
                     cpu_prozent=None, ram_prozent=None)

    assert status_des_clients(letzte) == OK


# --- ist_offline ---

def test_frische_messung_ist_online():
    assert ist_offline(messung("2026-12-10T09:04:00"), JETZT) is False


def test_messung_genau_fuenf_minuten_alt_ist_noch_online():
    assert ist_offline(messung("2026-12-10T09:00:00"), JETZT) is False


def test_messung_aelter_als_fuenf_minuten_ist_offline():
    assert ist_offline(messung("2026-12-10T08:59:59"), JETZT) is True


def test_stunden_alte_messung_ist_offline():
    assert ist_offline(messung("2026-12-10T03:00:00"), JETZT) is True


def test_client_ohne_messung_gilt_als_offline():
    assert ist_offline(None, JETZT) is True


def test_eigene_offline_zeit_kann_uebergeben_werden():
    alte_messung = messung("2026-12-10T08:00:00")

    assert ist_offline(alte_messung, JETZT, timedelta(hours=2)) is False


# --- probleme_der_messung ---

def test_ohne_ueberschreitung_gibt_es_keine_probleme():
    assert probleme_der_messung(messung()) == []


def test_genau_auf_dem_softlimit_ist_kein_problem():
    assert probleme_der_messung(messung(festplatte_prozent=80.0)) == []


def test_ueber_softlimit_nennt_das_softlimit():
    probleme = probleme_der_messung(messung(ram_prozent=88.0))

    assert probleme == [{
        "messwert": "ram_prozent",
        "wert": 88.0,
        "stufe": SOFT,
        "limit": 80,
    }]


def test_ueber_hardlimit_nennt_das_hardlimit():
    probleme = probleme_der_messung(messung(festplatte_prozent=95.5))

    assert probleme[0]["stufe"] == HARD
    assert probleme[0]["limit"] == 90


def test_mehrere_probleme_in_einer_messung():
    letzte = messung(festplatte_prozent=95.5, prozessanzahl=322)

    probleme = probleme_der_messung(letzte)

    messwerte = [problem["messwert"] for problem in probleme]
    assert sorted(messwerte) == ["festplatte_prozent", "prozessanzahl"]


def test_fehlender_wert_ist_kein_problem():
    assert probleme_der_messung(messung(cpu_prozent=None)) == []


# --- anzeige_stufe ---

def test_client_ohne_messung_hat_stufe_keine_daten():
    assert anzeige_stufe(None, JETZT) == KEINE_DATEN


def test_offline_geht_vor_dem_alten_status():
    alte_hard_messung = messung("2026-12-10T03:00:00", festplatte_prozent=95.5)

    assert anzeige_stufe(alte_hard_messung, JETZT) == OFFLINE


def test_online_client_bekommt_seinen_status():
    letzte = messung("2026-12-10T09:04:00", festplatte_prozent=95.5)

    assert anzeige_stufe(letzte, JETZT) == HARD


def test_genau_fuenf_minuten_alt_ist_noch_nicht_offline():
    assert anzeige_stufe(messung("2026-12-10T09:00:00"), JETZT) == OK


# --- Zusammenspiel mit den mitgelieferten Mock-Daten ---

def test_mockdaten_enthalten_alle_faelle_aus_dem_plan():
    clients = MockDatenquelle().hole_clients()
    letzte_messungen = [client["letzte_messung"] for client in clients]

    stati = [status_des_clients(letzte) for letzte in letzte_messungen]
    assert OK in stati
    assert SOFT in stati
    assert HARD in stati
    assert None in stati, "Ein Client ohne Messungen fehlt"

    vorhandene = [letzte for letzte in letzte_messungen if letzte is not None]
    offline = [ist_offline(letzte, JETZT) for letzte in vorhandene]
    assert True in offline, "Ein Client mit alter Messung fehlt"
    assert False in offline, "Ein Client mit aktueller Messung fehlt"

    festplatten = [letzte["festplatte_prozent"] for letzte in vorhandene]
    assert 80.0 in festplatten, "Ein Client genau auf dem Softlimit fehlt"

    temperaturen = [letzte["temperatur_grad"] for letzte in vorhandene]
    assert None in temperaturen, "Ein Client ohne Temperatur fehlt"
    assert any(wert is not None for wert in temperaturen), \
        "Ein Client mit Temperatur fehlt"
