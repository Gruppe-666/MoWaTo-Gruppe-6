import pytest

from src.frontend.konfiguration import (
    STANDARD_PORT,
    STANDARD_ZWISCHENSPEICHER_SEKUNDEN,
    lade_konfiguration,
)

# Platzhalter, kein echter Schlüssel.
SCHLUESSEL = "lese-schluessel-0123456789"


def api_umgebung(**weitere):
    """Gibt eine Umgebung für MOWATO_DATENQUELLE=api zurück."""
    umgebung = {
        "MOWATO_DATENQUELLE": "api",
        "MOWATO_BACKEND_URL": "http://backend.test:5001",
        "MOWATO_LESE_SCHLUESSEL": SCHLUESSEL,
    }
    umgebung.update(weitere)
    return umgebung


def test_ohne_angaben_mock_auf_localhost():
    konfiguration = lade_konfiguration({})

    assert konfiguration.datenquelle == "mock"
    assert konfiguration.host == "127.0.0.1"
    assert konfiguration.port == STANDARD_PORT
    assert konfiguration.zwischenspeicher_sekunden == \
        STANDARD_ZWISCHENSPEICHER_SEKUNDEN
    assert konfiguration.hinter_proxy is False


def test_api_mit_allen_angaben():
    konfiguration = lade_konfiguration(api_umgebung())

    assert konfiguration.datenquelle == "api"
    assert konfiguration.backend_url == "http://backend.test:5001"
    assert konfiguration.lese_schluessel == SCHLUESSEL


def test_unbekannte_datenquelle_ist_fehler():
    with pytest.raises(ValueError, match="gibt-es-nicht"):
        lade_konfiguration({"MOWATO_DATENQUELLE": "gibt-es-nicht"})


def test_api_ohne_backend_url_ist_fehler():
    umgebung = api_umgebung(MOWATO_BACKEND_URL="")

    with pytest.raises(ValueError, match="MOWATO_BACKEND_URL"):
        lade_konfiguration(umgebung)


def test_api_ohne_schluessel_ist_fehler():
    umgebung = api_umgebung(MOWATO_LESE_SCHLUESSEL="   ")

    with pytest.raises(ValueError, match="MOWATO_LESE_SCHLUESSEL"):
        lade_konfiguration(umgebung)


def test_host_und_port_aus_der_umgebung():
    # So läuft es im Container: auf allen Netzwerkschnittstellen.
    konfiguration = lade_konfiguration(
        {"MOWATO_HOST": "0.0.0.0", "MOWATO_PORT": "8080"})

    assert konfiguration.host == "0.0.0.0"
    assert konfiguration.port == 8080


def test_port_muss_eine_zahl_sein():
    with pytest.raises(ValueError, match="MOWATO_PORT"):
        lade_konfiguration({"MOWATO_PORT": "achtzig"})


def test_zwischenspeicher_null_ist_erlaubt():
    konfiguration = lade_konfiguration(
        {"MOWATO_ZWISCHENSPEICHER_SEKUNDEN": "0"})

    assert konfiguration.zwischenspeicher_sekunden == 0


def test_negativer_zwischenspeicher_ist_fehler():
    with pytest.raises(ValueError, match="mindestens 0"):
        lade_konfiguration({"MOWATO_ZWISCHENSPEICHER_SEKUNDEN": "-1"})


@pytest.mark.parametrize("text", ["1", "ja", "true", "JA", " yes "])
def test_hinter_proxy_ja(text):
    assert lade_konfiguration({"MOWATO_HINTER_PROXY": text}).hinter_proxy


@pytest.mark.parametrize("text", ["", "0", "nein", "false"])
def test_hinter_proxy_nein(text):
    assert not lade_konfiguration({"MOWATO_HINTER_PROXY": text}).hinter_proxy
