import pytest

from src.backend.konfiguration import (
    MINDESTLAENGE_SCHLUESSEL,
    STANDARD_AUFBEWAHRUNG_TAGE,
    STANDARD_HOST,
    STANDARD_PORT,
    lade_konfiguration,
    lies_aufbewahrung_tage,
)


def umgebung(**aenderungen):
    """Gibt eine vollständige Umgebung zurück; einzelne Werte lassen sich ändern."""
    werte = {
        "MOWATO_DATENBANK_URL": "postgresql://test.local/mowato",
        "MOWATO_CLIENT_SCHLUESSEL": "client-schluessel-0123456789",
        "MOWATO_LESE_SCHLUESSEL": "lese-schluessel-0123456789",
    }
    werte.update(aenderungen)
    return werte


def test_vollstaendige_umgebung_ergibt_konfiguration():
    konfiguration = lade_konfiguration(umgebung())

    assert konfiguration.datenbank_url == "postgresql://test.local/mowato"
    assert konfiguration.client_schluessel == "client-schluessel-0123456789"
    assert konfiguration.lese_schluessel == "lese-schluessel-0123456789"


def test_ohne_host_und_port_gelten_die_standardwerte():
    konfiguration = lade_konfiguration(umgebung())

    assert konfiguration.host == STANDARD_HOST
    assert konfiguration.port == STANDARD_PORT


def test_host_und_port_kommen_aus_der_umgebung():
    konfiguration = lade_konfiguration(
        umgebung(MOWATO_HOST="0.0.0.0", MOWATO_PORT="8080"))

    assert konfiguration.host == "0.0.0.0"
    assert konfiguration.port == 8080


def test_fehlende_datenbank_url_ist_fehler():
    werte = umgebung()
    del werte["MOWATO_DATENBANK_URL"]

    with pytest.raises(ValueError, match="MOWATO_DATENBANK_URL fehlt"):
        lade_konfiguration(werte)


def test_leerer_client_schluessel_ist_fehler():
    with pytest.raises(ValueError, match="MOWATO_CLIENT_SCHLUESSEL fehlt"):
        lade_konfiguration(umgebung(MOWATO_CLIENT_SCHLUESSEL="  "))


def test_zu_kurzer_lese_schluessel_ist_fehler():
    zu_kurz = "x" * (MINDESTLAENGE_SCHLUESSEL - 1)

    with pytest.raises(ValueError, match="MOWATO_LESE_SCHLUESSEL ist zu kurz"):
        lade_konfiguration(umgebung(MOWATO_LESE_SCHLUESSEL=zu_kurz))


def test_schluessel_genau_mit_mindestlaenge_ist_erlaubt():
    genau = "x" * MINDESTLAENGE_SCHLUESSEL

    konfiguration = lade_konfiguration(umgebung(MOWATO_LESE_SCHLUESSEL=genau))

    assert konfiguration.lese_schluessel == genau


def test_port_als_text_ist_fehler():
    with pytest.raises(ValueError, match="ganze Zahl"):
        lade_konfiguration(umgebung(MOWATO_PORT="abc"))


def test_aufbewahrung_ohne_angabe_ist_standard():
    assert lies_aufbewahrung_tage({}) == STANDARD_AUFBEWAHRUNG_TAGE


def test_aufbewahrung_kommt_aus_der_umgebung():
    assert lies_aufbewahrung_tage({"MOWATO_AUFBEWAHRUNG_TAGE": "90"}) == 90


def test_aufbewahrung_von_0_tagen_ist_fehler():
    # 0 Tage würde bei jedem Lauf alle Messungen löschen.
    with pytest.raises(ValueError, match="mindestens 1"):
        lies_aufbewahrung_tage({"MOWATO_AUFBEWAHRUNG_TAGE": "0"})
