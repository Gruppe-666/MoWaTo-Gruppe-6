import pytest

from src.backend.app import erstelle_app, pruefe_messung, speicher_aus_umgebung
from src.backend.datenbank import PostgresSpeicher


def gueltige_messung(**aenderungen):
    """Gibt eine gültige Messung zurück; einzelne Felder lassen sich ändern."""
    messung = {
        "client_id": "pc-labor-01",
        "rechnername": "pc-labor-01",
        "betriebssystem": "Windows",
        "zeitpunkt": "2026-12-10T09:00:00",
        "festplatte_prozent": 72.5,
        "prozessanzahl": 180,
        "cpu_prozent": 35.0,
        "ram_prozent": 61.2,
        "temperatur_grad": None,
    }
    messung.update(aenderungen)
    return messung


class FalscherSpeicher:
    """Attrappe für PostgresSpeicher: hält alles nur in einer Liste."""

    def __init__(self):
        self.messungen = []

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


@pytest.fixture
def speicher():
    return FalscherSpeicher()


@pytest.fixture
def client(speicher):
    # test_client() schickt Anfragen direkt an die App, ohne echten Server.
    return erstelle_app(speicher).test_client()


# --- pruefe_messung -------------------------------------------------------

def test_gueltige_messung_hat_keine_fehler():
    assert pruefe_messung(gueltige_messung()) == []


def test_temperatur_als_zahl_ist_gueltig():
    assert pruefe_messung(gueltige_messung(temperatur_grad=48.5)) == []


def test_prozentwerte_genau_auf_0_und_100_sind_gueltig():
    messung = gueltige_messung(festplatte_prozent=0, cpu_prozent=100,
                               ram_prozent=100.0)
    assert pruefe_messung(messung) == []


def test_prozessanzahl_0_ist_gueltig():
    assert pruefe_messung(gueltige_messung(prozessanzahl=0)) == []


def test_zusaetzliche_felder_werden_ignoriert():
    assert pruefe_messung(gueltige_messung(neues_feld="egal")) == []


def test_keine_liste_sondern_objekt_erwartet():
    assert pruefe_messung([gueltige_messung()]) == [
        "Die Messung muss ein JSON-Objekt sein."]


def test_fehlende_client_id_ist_fehler():
    messung = gueltige_messung()
    del messung["client_id"]
    assert pruefe_messung(messung) == ["client_id fehlt oder ist leer."]


def test_leerer_rechnername_ist_fehler():
    fehler = pruefe_messung(gueltige_messung(rechnername="   "))
    assert fehler == ["rechnername fehlt oder ist leer."]


def test_cpu_ueber_100_ist_fehler():
    fehler = pruefe_messung(gueltige_messung(cpu_prozent=100.1))
    assert fehler == ["cpu_prozent muss eine Zahl von 0 bis 100 sein."]


def test_negativer_ram_ist_fehler():
    fehler = pruefe_messung(gueltige_messung(ram_prozent=-1))
    assert fehler == ["ram_prozent muss eine Zahl von 0 bis 100 sein."]


def test_prozentwert_als_text_ist_fehler():
    fehler = pruefe_messung(gueltige_messung(festplatte_prozent="72"))
    assert fehler == ["festplatte_prozent muss eine Zahl von 0 bis 100 sein."]


def test_wahrheitswert_ist_keine_zahl():
    fehler = pruefe_messung(gueltige_messung(cpu_prozent=True))
    assert fehler == ["cpu_prozent muss eine Zahl von 0 bis 100 sein."]


def test_prozessanzahl_mit_komma_ist_fehler():
    fehler = pruefe_messung(gueltige_messung(prozessanzahl=180.5))
    assert fehler == ["prozessanzahl muss eine ganze Zahl ab 0 sein."]


def test_negative_prozessanzahl_ist_fehler():
    fehler = pruefe_messung(gueltige_messung(prozessanzahl=-1))
    assert fehler == ["prozessanzahl muss eine ganze Zahl ab 0 sein."]


def test_fehlende_temperatur_ist_fehler():
    messung = gueltige_messung()
    del messung["temperatur_grad"]
    assert pruefe_messung(messung) == [
        "temperatur_grad fehlt (null ist erlaubt)."]


def test_temperatur_als_text_ist_fehler():
    fehler = pruefe_messung(gueltige_messung(temperatur_grad="heiß"))
    assert fehler == ["temperatur_grad muss eine Zahl oder null sein."]


def test_fehlender_zeitpunkt_ist_fehler():
    messung = gueltige_messung()
    del messung["zeitpunkt"]
    assert pruefe_messung(messung) == ["zeitpunkt fehlt."]


def test_kein_datum_ist_fehler():
    fehler = pruefe_messung(gueltige_messung(zeitpunkt="gestern"))
    assert len(fehler) == 1
    assert "kein gültiges Datum" in fehler[0]


def test_zeitpunkt_mit_zeitzone_ist_fehler():
    fehler = pruefe_messung(
        gueltige_messung(zeitpunkt="2026-12-10T09:00:00+01:00"))
    assert fehler == ["zeitpunkt darf (noch) keine Zeitzone enthalten."]


def test_alle_fehler_werden_gesammelt():
    fehler = pruefe_messung({})
    # 3 Textfelder + Zeitpunkt + 3 Prozentfelder + Prozessanzahl + Temperatur
    assert len(fehler) == 9


# --- Endpunkte ------------------------------------------------------------

def test_status_antwortet_mit_ok(client):
    antwort = client.get("/status")

    assert antwort.status_code == 200
    assert antwort.get_json()["status"] == "OK"


def test_gueltige_messung_wird_gespeichert(client, speicher):
    antwort = client.post("/messwerte", json=gueltige_messung())

    assert antwort.status_code == 201
    assert speicher.messungen == [gueltige_messung()]


def test_ungueltige_messung_wird_abgelehnt_und_nicht_gespeichert(
        client, speicher):
    antwort = client.post("/messwerte", json=gueltige_messung(cpu_prozent=200))

    assert antwort.status_code == 400
    assert antwort.get_json()["fehler"] == [
        "cpu_prozent muss eine Zahl von 0 bis 100 sein."]
    assert speicher.messungen == []


def test_kaputtes_json_wird_abgelehnt(client, speicher):
    antwort = client.post("/messwerte", data="{kein json",
                          content_type="application/json")

    assert antwort.status_code == 400
    assert "kein gültiges JSON" in antwort.get_json()["fehler"][0]
    assert speicher.messungen == []


def test_clients_liefert_daten_des_speichers(client):
    client.post("/messwerte", json=gueltige_messung())

    antwort = client.get("/clients")

    assert antwort.status_code == 200
    assert antwort.get_json()[0]["id"] == "pc-labor-01"


def test_messungen_eines_bekannten_clients(client):
    antwort = client.get("/clients/pc-labor-01/messungen")

    assert antwort.status_code == 200
    assert antwort.get_json() == [{"zeitpunkt": "2026-12-10T09:00:00"}]


def test_messungen_eines_unbekannten_clients_ist_404(client):
    antwort = client.get("/clients/gibt-es-nicht/messungen")

    assert antwort.status_code == 404
    assert "gibt-es-nicht" in antwort.get_json()["fehler"][0]


# --- speicher_aus_umgebung ------------------------------------------------

def test_ohne_datenbank_url_gibt_es_einen_verstaendlichen_fehler(monkeypatch):
    monkeypatch.delenv("MOWATO_DATENBANK_URL", raising=False)

    with pytest.raises(ValueError, match="MOWATO_DATENBANK_URL"):
        speicher_aus_umgebung()


def test_datenbank_url_kommt_aus_der_umgebung(monkeypatch):
    monkeypatch.setenv("MOWATO_DATENBANK_URL", "postgresql://test.local/x")

    speicher = speicher_aus_umgebung()

    assert isinstance(speicher, PostgresSpeicher)
    assert speicher.verbindungs_url == "postgresql://test.local/x"
