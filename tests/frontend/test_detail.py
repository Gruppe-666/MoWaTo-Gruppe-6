"""Tests für die Detailseite: Aufbereitung (anzeige.py) und Seite (app.py)."""

import json
from datetime import datetime, timedelta

from src.client.alarm import HARD
from src.frontend.anzeige import (
    HOECHSTENS_PUNKTE,
    STANDARD_ZEITRAUM,
    ausduennen,
    baue_detail,
    baue_diagramme,
    baue_tabellenzeilen,
    finde_client,
    messungen_im_zeitraum,
    waehle_zeitraum,
)
from src.frontend.app import erstelle_app
from src.frontend.datenquelle import AnmeldungFehler, MockDatenquelle

JETZT = datetime(2026, 12, 10, 9, 5, 0)


def feste_uhr():
    """Attrappe für die Uhr: gibt immer JETZT zurück."""
    return JETZT


def messung(zeitpunkt="2026-12-10T09:00:00", festplatte_prozent=50.0,
            temperatur_grad=None):
    """Baut eine Messung, in der alle Werte im grünen Bereich liegen."""
    return {
        "zeitpunkt": zeitpunkt,
        "festplatte_prozent": festplatte_prozent,
        "prozessanzahl": 100,
        "cpu_prozent": 10.0,
        "ram_prozent": 20.0,
        "temperatur_grad": temperatur_grad,
    }


def vor(minuten):
    """Gibt den Zeitpunkt von vor so vielen Minuten als Text zurück."""
    return (JETZT - timedelta(minutes=minuten)).isoformat()


def client(messungen, client_id="pc-1"):
    """Baut einen Client so, wie hole_clients() ihn liefert."""
    letzte = messungen[-1] if messungen else None
    return {"id": client_id, "rechnername": client_id,
            "betriebssystem": "Linux", "letzte_messung": letzte}


# --- Zeitraum ---

def test_bekannter_zeitraum_bleibt():
    assert waehle_zeitraum("7d") == "7d"


def test_unbekannter_zeitraum_wird_standard():
    # Die Adresse kann jeder ändern, z. B. ?zeitraum=quatsch.
    assert waehle_zeitraum("quatsch") == STANDARD_ZEITRAUM
    assert waehle_zeitraum("") == STANDARD_ZEITRAUM


def test_nur_messungen_im_zeitraum():
    verlauf = [messung(vor(120)), messung(vor(60)), messung(vor(5))]

    im_zeitraum = messungen_im_zeitraum(verlauf, JETZT, timedelta(hours=1))

    assert [m["zeitpunkt"] for m in im_zeitraum] == [vor(60), vor(5)]


# --- ausduennen ---

def test_wenige_messungen_bleiben_alle():
    messungen = [messung(vor(i)) for i in range(10)]

    assert ausduennen(messungen, hoechstens=10) == messungen


def test_viele_messungen_werden_ausgeduennt():
    messungen = [messung(vor(i)) for i in range(1000, 0, -1)]

    ergebnis = ausduennen(messungen, hoechstens=HOECHSTENS_PUNKTE)

    assert len(ergebnis) <= HOECHSTENS_PUNKTE
    assert ergebnis[0] is messungen[0]


def test_die_neueste_messung_ist_immer_dabei():
    # 10 Messungen, höchstens 4: schritt 3 nimmt 0, 3, 6, 9. Bei 11 wäre
    # die letzte (10) nicht dabei und muss ergänzt werden.
    messungen = list(range(11))

    ergebnis = ausduennen(messungen, hoechstens=4)

    assert ergebnis[-1] == 10
    assert len(ergebnis) <= 4


# --- baue_diagramme ---

def test_diagramme_haben_zeitpunkte_und_eine_reihe_je_messwert():
    daten = baue_diagramme([messung("2026-12-10T08:55:00"),
                            messung("2026-12-10T09:00:00")])

    assert daten["zeitpunkte"] == ["10.12. 08:55", "10.12. 09:00"]
    namen = [reihe["name"] for reihe in daten["reihen"]]
    assert namen == ["CPU", "RAM", "Festplatte", "Prozesse", "Temperatur"]


def test_reihe_enthaelt_werte_und_grenzwerte():
    daten = baue_diagramme([messung(festplatte_prozent=95.5)])

    platte = daten["reihen"][2]
    assert platte["werte"] == [95.5]
    assert platte["softlimit"] == 80
    assert platte["hardlimit"] == 90
    assert platte["einheit"] == "%"


def test_fehlende_werte_bleiben_none_und_nicht_null():
    # None wird in JSON zu null. Chart.js zeigt dort eine Lücke. Eine 0
    # würde dagegen einen falschen Absturz auf 0 °C zeichnen.
    daten = baue_diagramme([messung(temperatur_grad=None),
                            messung(temperatur_grad=55.0)])

    temperatur = daten["reihen"][4]
    assert temperatur["werte"] == [None, 55.0]
    assert temperatur["hat_werte"] is True
    assert temperatur["softlimit"] is None


def test_reihe_ganz_ohne_werte():
    daten = baue_diagramme([messung(temperatur_grad=None)])

    assert daten["reihen"][4]["hat_werte"] is False


def test_diagrammdaten_lassen_sich_als_json_schreiben():
    # Die Vorlage schreibt sie mit |tojson in die Seite.
    json.dumps(baue_diagramme([messung()]))


# --- Tabelle und baue_detail ---

def test_tabelle_neueste_zuerst():
    zeilen = baue_tabellenzeilen([messung("2026-12-10T08:55:00"),
                                  messung("2026-12-10T09:00:00")])

    assert [zeile["zeitpunkt"] for zeile in zeilen] == [
        "10.12.2026 09:00", "10.12.2026 08:55"]
    assert len(zeilen[0]["zellen"]) == 5


def test_tabelle_hoechstens_anzahl_zeilen():
    messungen = [messung(vor(i)) for i in range(30, 0, -1)]

    assert len(baue_tabellenzeilen(messungen, anzahl=20)) == 20


def test_detail_mit_problem():
    verlauf = [messung(vor(10)), messung(vor(5), festplatte_prozent=95.5)]

    detail = baue_detail(client(verlauf), verlauf, JETZT, "24h")

    assert detail["kopf"]["status_text"] == "hard: Festplatte"
    assert [p["stufe"] for p in detail["probleme"]] == [HARD]
    assert detail["anzahl_messungen"] == 2
    assert detail["zeitraum_text"] == "24 Stunden"


def test_detail_markiert_den_gewaehlten_zeitraum():
    detail = baue_detail(client([]), [], JETZT, "7d")

    aktiv = [e["kuerzel"] for e in detail["zeitraum_auswahl"] if e["aktiv"]]
    assert aktiv == ["7d"]


def test_finde_client():
    clients = [client([], "a"), client([], "b")]

    assert finde_client(clients, "b")["id"] == "b"
    assert finde_client(clients, "c") is None


# --- Die Detailseite im Browser ---

def baue_testclient(tmp_path, clients):
    """Legt Mock-Daten an und gibt den Test-Client von Flask zurück."""
    pfad = tmp_path / "mockdaten.json"
    pfad.write_text(json.dumps({"clients": clients}), encoding="utf-8")
    return erstelle_app(MockDatenquelle(pfad), feste_uhr).test_client()


def mock_client(client_id, messungen):
    """Baut einen Client im Format von mockdaten.json."""
    return {"id": client_id, "rechnername": client_id,
            "betriebssystem": "Linux", "messungen": messungen}


def test_detailseite_zeigt_verlauf(tmp_path):
    clients = [mock_client("pc-1", [messung(vor(10)), messung(vor(5))])]

    antwort = baue_testclient(tmp_path, clients).get("/clients/pc-1")

    assert antwort.status_code == 200
    html = antwort.get_data(as_text=True)
    assert "<h1>pc-1</h1>" in html
    assert 'id="verlauf-daten"' in html
    assert "/static/vendor/chart.umd.min.js" in html
    assert "/static/verlauf.js" in html
    assert "2 Messungen" in html


def test_detailseite_mit_zeitraum_aus_der_adresse(tmp_path):
    # Die Messung ist 2 Stunden alt: in 24 Stunden dabei, in 1 Stunde nicht.
    clients = [mock_client("pc-1", [messung(vor(120))])]
    testclient = baue_testclient(tmp_path, clients)

    html_1h = testclient.get("/clients/pc-1?zeitraum=1h").get_data(as_text=True)
    html_24h = testclient.get("/clients/pc-1?zeitraum=24h").get_data(as_text=True)

    assert "Keine Messungen in den letzten 1 Stunde" in html_1h
    assert 'id="verlauf-daten"' not in html_1h
    assert "1 Messungen in den letzten 24 Stunden" in html_24h


def test_detailseite_unbekannter_client_ist_404(tmp_path):
    antwort = baue_testclient(tmp_path, []).get("/clients/gibt-es-nicht")

    assert antwort.status_code == 404
    assert "Nicht gefunden" in antwort.get_data(as_text=True)


def test_detailseite_mit_schraegstrich_in_der_id(tmp_path):
    # Der Link aus der Übersicht (detail_url) muss auch hier ankommen.
    clients = [mock_client("pc labor/1", [messung(vor(5))])]

    antwort = baue_testclient(tmp_path, clients).get("/clients/pc%20labor/1")

    assert antwort.status_code == 200


def test_diagrammdaten_koennen_kein_skript_einschleusen(tmp_path):
    # |tojson maskiert < und >. Sonst könnte ein Rechnername wie
    # "</script><script>..." das JSON verlassen und Code ausführen.
    name = "</script><script>alert(1)</script>"
    clients = [mock_client(name, [messung(vor(5))])]
    testclient = baue_testclient(tmp_path, clients)

    html = testclient.get("/clients/" + name.replace("/", "%2F")) \
        .get_data(as_text=True)

    assert "<script>alert(1)</script>" not in html


def test_mitgelieferte_mockdaten_haben_detailseiten():
    testclient = erstelle_app(MockDatenquelle(), feste_uhr).test_client()

    for eintrag in MockDatenquelle().hole_clients():
        antwort = testclient.get("/clients/" + eintrag["id"])
        assert antwort.status_code == 200, eintrag["id"]


def test_diagramm_skript_wird_ausgeliefert(tmp_path):
    testclient = baue_testclient(tmp_path, [])

    for datei in ["verlauf.js", "vendor/chart.umd.min.js"]:
        antwort = testclient.get("/static/" + datei)
        assert antwort.status_code == 200, datei
        antwort.close()


# --- Betrieb: /status, Header, Fehler ---

def test_status_ohne_backend():
    class KaputteQuelle:
        def hole_clients(self):
            raise AssertionError("/status darf das Backend nicht fragen")

    antwort = erstelle_app(KaputteQuelle(), feste_uhr).test_client() \
        .get("/status")

    assert antwort.status_code == 200
    assert antwort.get_json()["status"] == "OK"


def test_sicherheits_header_bei_jeder_antwort(tmp_path):
    antwort = baue_testclient(tmp_path, []).get("/")

    assert "script-src 'self'" in antwort.headers["Content-Security-Policy"]
    assert antwort.headers["X-Content-Type-Options"] == "nosniff"


def test_falscher_schluessel_zeigt_eigene_meldung():
    class AbweisendesBackend:
        def hole_clients(self):
            raise AnmeldungFehler("401")

    testclient = erstelle_app(AbweisendesBackend(), feste_uhr).test_client()

    seite = testclient.get("/")
    alarme = testclient.get("/alarme.json")

    assert seite.status_code == 502
    assert "Lese-Schlüssel" in seite.get_data(as_text=True)
    # alarm.js versteht nur JSON, auch im Fehlerfall.
    assert alarme.status_code == 502
    assert alarme.mimetype == "application/json"
