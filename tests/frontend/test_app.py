import json
from datetime import datetime, timedelta

import pytest

from src.client.alarm import HARD, OK, SOFT
from src.frontend.app import (
    DARSTELLUNG,
    MOCK_JETZT,
    NICHT_VERFUEGBAR,
    aktuelle_probleme,
    alarm_meldungen,
    balken_breite,
    baue_kacheln,
    baue_testalarm,
    baue_uebersicht,
    baue_zelle,
    datenquelle_aus_umgebung,
    detail_url,
    erstelle_app,
    formatiere_alter,
    formatiere_dauer,
    formatiere_wert,
    formatiere_zeitpunkt,
    ist_testalarm_erlaubt,
    uhr_fuer,
    zusammenfassung,
)
from src.frontend.datenquelle import ApiDatenquelle, BackendFehler, MockDatenquelle
from src.frontend.status import KEINE_DATEN, OFFLINE, status_der_messung

# Feste "aktuelle Zeit" für alle Tests, damit sie immer gleich ausgehen.
JETZT = datetime(2026, 12, 10, 9, 5, 0)


def feste_uhr():
    """Attrappe für die Uhr: gibt immer JETZT zurück."""
    return JETZT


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


def mock_client(rechnername, messungen):
    """Baut einen Client im Format von mockdaten.json (mit allen Messungen)."""
    return {"id": rechnername, "rechnername": rechnername,
            "betriebssystem": "Linux", "messungen": messungen}


def abschnitt(html, anfang, ende):
    """Gibt den Teil des HTML zwischen anfang und ende zurück."""
    # Legende, Problemliste und Tabelle enthalten teils dieselben Klassen und
    # Texte. Ein Test, der die ganze Seite durchsucht, wäre darum oft immer
    # grün. Deshalb schauen die Tests gezielt in einen Abschnitt.
    return html.split(anfang)[1].split(ende)[0]


def tabelleninhalt(html):
    """Gibt nur den Inhalt der Tabelle (<tbody>) zurück."""
    return abschnitt(html, "<tbody>", "</tbody>")


def problemliste(html):
    """Gibt nur den Abschnitt 'Aktuelle Probleme' zurück."""
    return abschnitt(html, 'id="titel-probleme"', 'id="titel-clients"')


# --- formatiere_zeitpunkt und formatiere_wert ---

def test_zeitpunkt_wird_deutsch_formatiert():
    assert formatiere_zeitpunkt(messung("2026-12-10T09:00:00")) == \
        "10.12.2026 09:00"


def test_ohne_messung_steht_keine_daten_da():
    assert formatiere_zeitpunkt(None) == KEINE_DATEN


def test_kommazahl_bekommt_deutsches_komma():
    assert formatiere_wert(95.5, "%") == "95,5 %"


def test_ganze_zahl_ohne_nachkommastelle():
    assert formatiere_wert(322, "") == "322"


def test_fehlender_wert_ist_nicht_verfuegbar_und_nicht_null():
    assert formatiere_wert(None, "%") == NICHT_VERFUEGBAR


def test_null_ist_ein_echter_wert():
    # 0 ist ein gültiger Messwert und darf nicht als "fehlt" gelten.
    assert formatiere_wert(0.0, "%") == "0,0 %"


# --- formatiere_dauer und formatiere_alter ---

def test_weniger_als_eine_minute_ist_gerade_eben():
    assert formatiere_alter(JETZT - timedelta(seconds=59), JETZT) == \
        "gerade eben"


def test_genau_eine_minute():
    assert formatiere_alter(JETZT - timedelta(minutes=1), JETZT) == \
        "vor 1 Min."


def test_59_minuten_sind_noch_minuten():
    assert formatiere_alter(JETZT - timedelta(minutes=59), JETZT) == \
        "vor 59 Min."


def test_60_minuten_sind_eine_stunde():
    assert formatiere_alter(JETZT - timedelta(minutes=60), JETZT) == \
        "vor 1 Std."


def test_angefangene_stunden_werden_abgerundet():
    vor_6_std_5_min = JETZT - timedelta(hours=6, minutes=5)

    assert formatiere_alter(vor_6_std_5_min, JETZT) == "vor 6 Std."


def test_ein_tag_und_mehrere_tage():
    assert formatiere_dauer(JETZT - timedelta(days=1), JETZT) == "1 Tag"
    assert formatiere_dauer(JETZT - timedelta(days=3), JETZT) == "3 Tagen"


def test_zeitpunkt_in_der_zukunft_ist_gerade_eben():
    assert formatiere_alter(JETZT + timedelta(minutes=10), JETZT) == \
        "gerade eben"


# --- balken_breite und baue_zelle ---

def test_balken_bei_prozent_ist_der_wert():
    assert balken_breite("festplatte_prozent", 72.4) == 72


def test_balken_bei_prozessen_bezogen_auf_hardlimit():
    # Hardlimit Prozessanzahl ist 400, also sind 200 die Hälfte.
    assert balken_breite("prozessanzahl", 200) == 50


def test_balken_ist_hoechstens_voll():
    assert balken_breite("prozessanzahl", 800) == 100


def test_ohne_grenzwerte_gibt_es_keinen_balken():
    assert balken_breite("temperatur_grad", 62.0) is None


def test_ohne_wert_gibt_es_keinen_balken():
    assert balken_breite("cpu_prozent", None) is None


def test_zelle_ueber_hardlimit():
    letzte = messung(festplatte_prozent=95.5)

    zelle = baue_zelle("festplatte_prozent", letzte,
                       status_der_messung(letzte))

    assert zelle == {
        "text": "95,5 %",
        "fehlt": False,
        "klasse": "wert-hard",
        "symbol": DARSTELLUNG[HARD]["symbol"],
        "balken": 96,
    }


def test_zelle_genau_auf_softlimit_ist_ok_ohne_symbol():
    letzte = messung(festplatte_prozent=80.0)

    zelle = baue_zelle("festplatte_prozent", letzte,
                       status_der_messung(letzte))

    assert zelle["klasse"] == "wert-ok"
    assert zelle["symbol"] == ""


def test_zelle_mit_fehlendem_wert():
    letzte = messung(temperatur_grad=None)

    zelle = baue_zelle("temperatur_grad", letzte, status_der_messung(letzte))

    assert zelle["text"] == NICHT_VERFUEGBAR
    assert zelle["fehlt"] is True
    assert zelle["balken"] is None


def test_zelle_ohne_messung():
    zelle = baue_zelle("cpu_prozent", None, {})

    assert zelle["text"] == NICHT_VERFUEGBAR
    assert zelle["klasse"] == "wert-unbewertet"


# --- baue_uebersicht ---

def test_uebersicht_normalfall():
    zeilen = baue_uebersicht([client("pc-1", messung())], JETZT)

    zeile = zeilen[0]
    assert zeile["rechnername"] == "pc-1"
    assert zeile["stufe"] == OK
    assert zeile["status_text"] == OK
    assert zeile["letzte_meldung"] == "vor 5 Min."
    assert zeile["letzte_meldung_genau"] == "10.12.2026 09:00"
    assert zeile["detail_url"] == "/clients/pc-1"
    assert len(zeile["zellen"]) == 5


def test_status_nennt_den_grund():
    letzte = messung(festplatte_prozent=95.5)

    zeilen = baue_uebersicht([client("pc-1", letzte)], JETZT)

    assert zeilen[0]["status_text"] == "hard: Festplatte"
    assert zeilen[0]["status_klasse"] == "stufe-hard"


def test_status_nennt_nur_die_schlechteste_stufe():
    # Festplatte hard, Prozesse nur soft: Der Grund ist nur die Festplatte.
    letzte = messung(festplatte_prozent=95.5, prozessanzahl=322)

    zeilen = baue_uebersicht([client("pc-1", letzte)], JETZT)

    assert zeilen[0]["status_text"] == "hard: Festplatte"


def test_status_nennt_mehrere_gruende_gleicher_stufe():
    letzte = messung(cpu_prozent=85.0, ram_prozent=88.0)

    zeilen = baue_uebersicht([client("pc-1", letzte)], JETZT)

    assert zeilen[0]["status_text"] == "soft: CPU, RAM"


def test_offline_client_zeigt_den_letzten_status():
    alte = messung("2026-12-10T03:00:00")

    zeilen = baue_uebersicht([client("pc-alt", alte)], JETZT)

    assert zeilen[0]["stufe"] == OFFLINE
    assert zeilen[0]["status_text"] == "offline (zuletzt: ok)"
    assert zeilen[0]["letzte_meldung"] == "vor 6 Std."


def test_uebersicht_client_ohne_messungen():
    zeilen = baue_uebersicht([client("pc-neu", None)], JETZT)

    assert zeilen[0]["stufe"] == KEINE_DATEN
    assert zeilen[0]["letzte_meldung"] == "noch nie"
    texte = [zelle["text"] for zelle in zeilen[0]["zellen"]]
    assert texte == [NICHT_VERFUEGBAR] * 5


def test_probleme_stehen_oben_in_der_tabelle():
    clients = [
        client("a-ok", messung()),
        client("b-neu", None),
        client("c-alt", messung("2026-12-10T03:00:00")),
        client("d-soft", messung(ram_prozent=88.0)),
        client("e-hard", messung(festplatte_prozent=95.5)),
    ]

    zeilen = baue_uebersicht(clients, JETZT)

    namen = [zeile["rechnername"] for zeile in zeilen]
    assert namen == ["e-hard", "d-soft", "c-alt", "b-neu", "a-ok"]


def test_gleiche_stufe_nach_rechnername_sortiert():
    clients = [client("pc-b", messung()), client("pc-a", messung())]

    namen = [zeile["rechnername"] for zeile in baue_uebersicht(clients, JETZT)]

    assert namen == ["pc-a", "pc-b"]


def test_uebersicht_ohne_clients_ist_leer():
    assert baue_uebersicht([], JETZT) == []


def test_detail_url_mit_sonderzeichen():
    assert detail_url({"id": "pc labor/1"}) == "/clients/pc%20labor/1"


# --- zusammenfassung und baue_kacheln ---

def test_zusammenfassung_zaehlt_jede_stufe():
    clients = [
        client("ok-1", messung()),
        client("ok-2", messung()),
        client("hard", messung(festplatte_prozent=95.5)),
        client("alt", messung("2026-12-10T03:00:00")),
        client("neu", None),
    ]

    anzahl = zusammenfassung(baue_uebersicht(clients, JETZT))

    assert anzahl == {"gesamt": 5, OK: 2, SOFT: 0, HARD: 1,
                      OFFLINE: 1, KEINE_DATEN: 1}


def test_stufen_ergeben_zusammen_gesamt():
    clients = MockDatenquelle().hole_clients()

    anzahl = zusammenfassung(baue_uebersicht(clients, JETZT))

    summe = anzahl[OK] + anzahl[SOFT] + anzahl[HARD] + \
        anzahl[OFFLINE] + anzahl[KEINE_DATEN]
    assert summe == anzahl["gesamt"]


def test_zusammenfassung_ohne_clients():
    assert zusammenfassung([])["gesamt"] == 0


def test_kacheln_in_fester_reihenfolge():
    anzahl = zusammenfassung([])

    titel = [kachel["titel"] for kachel in baue_kacheln(anzahl)]

    assert titel == ["gesamt", OK, SOFT, HARD, OFFLINE, KEINE_DATEN]


# --- aktuelle_probleme ---

def test_problem_text_mit_wert_und_limit():
    clients = [client("srv-1", messung(festplatte_prozent=95.5))]

    probleme = aktuelle_probleme(clients, JETZT)

    assert len(probleme) == 1
    assert probleme[0]["stufe"] == HARD
    assert probleme[0]["text"] == "Festplatte 95,5 % (Hardlimit 90 %)"


def test_problem_ohne_einheit():
    clients = [client("srv-1", messung(prozessanzahl=322))]

    probleme = aktuelle_probleme(clients, JETZT)

    assert probleme[0]["text"] == "Prozesse 322 (Softlimit 250)"


def test_offline_mit_dauer():
    clients = [client("pc-alt", messung("2026-12-10T03:00:00"))]

    probleme = aktuelle_probleme(clients, JETZT)

    assert probleme[0]["stufe"] == OFFLINE
    assert probleme[0]["text"] == "offline seit 6 Std."


def test_offline_client_meldet_keine_alten_grenzwerte():
    alte_hard = messung("2026-12-10T03:00:00", festplatte_prozent=95.5)

    probleme = aktuelle_probleme([client("pc-alt", alte_hard)], JETZT)

    assert [problem["stufe"] for problem in probleme] == [OFFLINE]


def test_ein_eintrag_pro_ueberschrittenem_grenzwert():
    letzte = messung(festplatte_prozent=95.5, prozessanzahl=322)

    probleme = aktuelle_probleme([client("srv-1", letzte)], JETZT)

    assert [problem["stufe"] for problem in probleme] == [HARD, SOFT]


def test_probleme_sortiert_hard_vor_soft_vor_offline():
    clients = [
        client("a-alt", messung("2026-12-10T03:00:00")),
        client("b-soft", messung(ram_prozent=88.0)),
        client("c-hard", messung(festplatte_prozent=95.5)),
    ]

    probleme = aktuelle_probleme(clients, JETZT)

    namen = [problem["rechnername"] for problem in probleme]
    assert namen == ["c-hard", "b-soft", "a-alt"]


def test_genau_auf_dem_limit_ist_kein_problem():
    clients = [client("pc-1", messung(festplatte_prozent=80.0))]

    assert aktuelle_probleme(clients, JETZT) == []


def test_client_ohne_messungen_ist_kein_problem():
    assert aktuelle_probleme([client("pc-neu", None)], JETZT) == []


# --- Schlüssel und Alarmton ---

def test_schluessel_aus_client_messwert_und_stufe():
    clients = [client("srv-1", messung(festplatte_prozent=95.5))]

    probleme = aktuelle_probleme(clients, JETZT)

    assert probleme[0]["schluessel"] == "srv-1|festplatte_prozent|hard"


def test_schluessel_bleibt_gleich_wenn_sich_der_wert_aendert():
    # Wichtigster Fall: Steigt die Festplatte von 95 auf 96 %, ist das kein
    # neues Problem. Sonst würde es bei jeder Messung piepen.
    vorher = aktuelle_probleme(
        [client("srv-1", messung(festplatte_prozent=95.0))], JETZT)
    nachher = aktuelle_probleme(
        [client("srv-1", messung(festplatte_prozent=96.0))], JETZT)

    assert vorher[0]["text"] != nachher[0]["text"]
    assert vorher[0]["schluessel"] == nachher[0]["schluessel"]


def test_schluessel_aendert_sich_von_soft_zu_hard():
    # Wird aus einer Warnung ein Alarm, ist das ein neues Problem.
    soft = aktuelle_probleme(
        [client("srv-1", messung(festplatte_prozent=85.0))], JETZT)
    hard = aktuelle_probleme(
        [client("srv-1", messung(festplatte_prozent=95.0))], JETZT)

    assert soft[0]["schluessel"] != hard[0]["schluessel"]


def test_schluessel_je_messwert_verschieden():
    letzte = messung(festplatte_prozent=95.5, ram_prozent=97.0)

    probleme = aktuelle_probleme([client("srv-1", letzte)], JETZT)

    schluessel = [problem["schluessel"] for problem in probleme]
    assert len(schluessel) == len(set(schluessel))


def test_schluessel_fuer_offline():
    clients = [client("pc-alt", messung("2026-12-10T03:00:00"))]

    probleme = aktuelle_probleme(clients, JETZT)

    assert probleme[0]["schluessel"] == "pc-alt|offline|offline"


def test_ton_bei_hard_und_offline():
    clients = [
        client("a-alt", messung("2026-12-10T03:00:00")),
        client("c-hard", messung(festplatte_prozent=95.5)),
    ]

    meldungen = alarm_meldungen(aktuelle_probleme(clients, JETZT))

    assert [meldung["stufe"] for meldung in meldungen] == [HARD, OFFLINE]


def test_kein_ton_bei_soft():
    clients = [client("b-soft", messung(ram_prozent=88.0))]

    assert alarm_meldungen(aktuelle_probleme(clients, JETZT)) == []


def test_alarm_meldung_enthaelt_nur_was_der_browser_braucht():
    clients = [client("srv-1", messung(festplatte_prozent=95.5))]

    meldungen = alarm_meldungen(aktuelle_probleme(clients, JETZT))

    assert meldungen == [{
        "schluessel": "srv-1|festplatte_prozent|hard",
        "rechnername": "srv-1",
        "stufe": HARD,
        "text": "Festplatte 95,5 % (Hardlimit 90 %)",
    }]


# --- Darstellung der Stufen ---

def test_jede_stufe_hat_symbol_und_klasse():
    for stufe in [OK, SOFT, HARD, OFFLINE, KEINE_DATEN]:
        assert DARSTELLUNG[stufe]["symbol"] != ""
        assert DARSTELLUNG[stufe]["klasse"].startswith("stufe-")


def test_stufen_sind_auch_ohne_farbe_unterscheidbar():
    # Farbe allein reicht nicht (Farbsehschwäche): Jede Stufe braucht ein
    # eigenes Symbol.
    symbole = [eintrag["symbol"] for eintrag in DARSTELLUNG.values()]

    assert len(symbole) == len(set(symbole))


# --- Datenquelle und Uhr wählen ---

def test_ohne_umgebungsvariable_wird_mock_genommen(monkeypatch):
    monkeypatch.delenv("MOWATO_DATENQUELLE", raising=False)

    assert isinstance(datenquelle_aus_umgebung(), MockDatenquelle)


def test_unbekannte_datenquelle_ist_fehler(monkeypatch):
    monkeypatch.setenv("MOWATO_DATENQUELLE", "gibt-es-nicht")

    with pytest.raises(ValueError):
        datenquelle_aus_umgebung()


def test_api_datenquelle_aus_der_umgebung(monkeypatch):
    monkeypatch.setenv("MOWATO_DATENQUELLE", "api")
    monkeypatch.setenv("MOWATO_BACKEND_URL", "http://backend.test:5001")
    monkeypatch.setenv("MOWATO_LESE_SCHLUESSEL", "lese-schluessel-0123456789")

    quelle = datenquelle_aus_umgebung()

    assert isinstance(quelle, ApiDatenquelle)
    assert quelle.basis_url == "http://backend.test:5001"
    assert quelle.schluessel == "lese-schluessel-0123456789"


def test_api_datenquelle_ohne_backend_url_ist_fehler(monkeypatch):
    monkeypatch.setenv("MOWATO_DATENQUELLE", "api")
    monkeypatch.delenv("MOWATO_BACKEND_URL", raising=False)
    monkeypatch.setenv("MOWATO_LESE_SCHLUESSEL", "lese-schluessel-0123456789")

    with pytest.raises(ValueError, match="MOWATO_BACKEND_URL"):
        datenquelle_aus_umgebung()


def test_nicht_erreichbares_backend_zeigt_hinweis_mit_503():
    class WegesBackend:
        """Datenquelle, deren Backend nicht antwortet."""

        def hole_clients(self):
            raise BackendFehler("Verbindung verweigert")

    testclient = erstelle_app(WegesBackend(), feste_uhr).test_client()

    seite = testclient.get("/")
    alarme = testclient.get("/alarme.json")

    assert seite.status_code == 503
    assert "Backend ist gerade nicht erreichbar" in seite.get_data(as_text=True)
    assert alarme.status_code == 503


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
    clients = [mock_client("pc-1", [messung()]), mock_client("srv-1", [])]

    antwort = baue_testclient(tmp_path, clients).get("/")

    assert antwort.status_code == 200
    tabelle = tabelleninhalt(antwort.get_data(as_text=True))
    assert "pc-1" in tabelle
    assert "srv-1" in tabelle


def test_startseite_ohne_clients_zeigt_hinweis(tmp_path):
    html = baue_testclient(tmp_path, []).get("/").get_data(as_text=True)

    assert "Keine Clients vorhanden." in html
    assert "Keine Probleme" in html


def test_seite_zeigt_problem_mit_grund(tmp_path):
    clients = [mock_client("srv-1", [messung(festplatte_prozent=95.5)])]

    html = baue_testclient(tmp_path, clients).get("/").get_data(as_text=True)

    assert "Festplatte 95,5 % (Hardlimit 90 %)" in problemliste(html)
    assert "Keine Probleme" not in html
    tabelle = tabelleninhalt(html)
    assert 'class="plakette stufe-hard"' in tabelle
    assert "hard: Festplatte" in tabelle


def test_ok_client_ist_nicht_als_hard_markiert(tmp_path):
    clients = [mock_client("pc-1", [messung()])]

    html = baue_testclient(tmp_path, clients).get("/").get_data(as_text=True)

    tabelle = tabelleninhalt(html)
    assert 'class="plakette stufe-ok"' in tabelle
    assert "stufe-hard" not in tabelle
    assert "Keine Probleme" in problemliste(html)


def test_seite_zeigt_fehlende_werte_als_nicht_verfuegbar(tmp_path):
    clients = [mock_client("pc-1", [messung(temperatur_grad=None)])]

    html = baue_testclient(tmp_path, clients).get("/").get_data(as_text=True)

    assert NICHT_VERFUEGBAR in tabelleninhalt(html)


def test_seite_zeigt_genaues_datum_als_tooltip(tmp_path):
    clients = [mock_client("pc-1", [messung()])]

    html = baue_testclient(tmp_path, clients).get("/").get_data(as_text=True)

    assert 'title="10.12.2026 09:00"' in tabelleninhalt(html)


def test_rechnername_ist_link_zur_detailseite(tmp_path):
    clients = [mock_client("pc-1", [messung()])]

    html = baue_testclient(tmp_path, clients).get("/").get_data(as_text=True)

    # Nur das Linkziel prüfen, nicht jedes Zeichen des Tags: Sonst bricht
    # der Test schon, wenn jemand eine CSS-Klasse ergänzt.
    assert 'href="/clients/pc-1"' in tabelleninhalt(html)


def test_offline_client_hat_graue_zeile(tmp_path):
    clients = [mock_client("pc-alt", [messung("2026-12-10T03:00:00")])]

    html = baue_testclient(tmp_path, clients).get("/").get_data(as_text=True)

    assert '<tr class="zeile-stufe-offline">' in tabelleninhalt(html)
    assert "offline seit 6 Std." in problemliste(html)


def test_html_im_rechnernamen_wird_nicht_ausgefuehrt(tmp_path):
    clients = [mock_client("<script>alert(1)</script>", [])]

    html = baue_testclient(tmp_path, clients).get("/").get_data(as_text=True)

    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_stylesheet_wird_ausgeliefert(tmp_path):
    testclient = baue_testclient(tmp_path, [])

    antwort = testclient.get("/static/stil.css")

    assert antwort.status_code == 200
    assert ".stufe-hard" in antwort.get_data(as_text=True)
    antwort.close()


# --- Alarmton: /alarme.json und alarm.js ---

def test_alarme_json_liefert_hard_alarm(tmp_path):
    clients = [mock_client("srv-1", [messung(festplatte_prozent=95.5)])]

    antwort = baue_testclient(tmp_path, clients).get("/alarme.json")

    assert antwort.status_code == 200
    assert antwort.mimetype == "application/json"
    alarme = antwort.get_json()["alarme"]
    assert [alarm["schluessel"] for alarm in alarme] == [
        "srv-1|festplatte_prozent|hard"]


def test_alarme_json_ohne_probleme_ist_leere_liste(tmp_path):
    clients = [mock_client("pc-1", [messung()])]

    antwort = baue_testclient(tmp_path, clients).get("/alarme.json")

    assert antwort.get_json() == {"alarme": []}


def test_alarme_json_liest_die_daten_bei_jeder_abfrage_neu(tmp_path):
    # So kommt ein neuer Alarm an: Die Daten ändern sich, während die Seite
    # offen ist, und die nächste Abfrage liefert ihn mit.
    testclient = baue_testclient(tmp_path, [mock_client("pc-1", [messung()])])
    vorher = testclient.get("/alarme.json").get_json()["alarme"]
    neue_daten = {"clients": [
        mock_client("pc-1", [messung(festplatte_prozent=95.5)])]}
    pfad = tmp_path / "mockdaten.json"
    pfad.write_text(json.dumps(neue_daten), encoding="utf-8")

    nachher = testclient.get("/alarme.json").get_json()["alarme"]

    assert vorher == []
    assert len(nachher) == 1


def test_startseite_bindet_alarmskript_und_knopf_ein(tmp_path):
    html = baue_testclient(tmp_path, []).get("/").get_data(as_text=True)

    assert "/static/alarm.js" in html
    assert 'id="ton-knopf"' in html
    assert 'data-adresse="/alarme.json"' in html


def test_alarmskript_wird_ausgeliefert(tmp_path):
    testclient = baue_testclient(tmp_path, [])

    antwort = testclient.get("/static/alarm.js")

    assert antwort.status_code == 200
    assert "function spieleTon" in antwort.get_data(as_text=True)
    antwort.close()


# --- Testalarm zum Vorführen ---

class AndereDatenquelle:
    """Attrappe für eine Datenquelle ohne Mock-Daten, z. B. später die API."""

    def hole_clients(self):
        """Gibt keine Clients zurück, mehr braucht der Test nicht."""
        return []


def baue_testclient_ohne_mock():
    """Gibt den Test-Client einer App zurück, die keine Mock-Daten nutzt."""
    app = erstelle_app(AndereDatenquelle(), feste_uhr)
    return app.test_client()


def test_baue_testalarm():
    assert baue_testalarm(3) == {
        "schluessel": "demo-pc|testalarm|3",
        "rechnername": "demo-pc",
        "stufe": HARD,
        "text": "Testalarm Nr. 3 (nur zur Vorführung)",
    }


def test_testalarm_nur_mit_mock_daten():
    assert ist_testalarm_erlaubt(MockDatenquelle()) is True
    assert ist_testalarm_erlaubt(AndereDatenquelle()) is False


def test_testalarm_kommt_bei_alarme_json_mit(tmp_path):
    testclient = baue_testclient(tmp_path, [mock_client("pc-1", [messung()])])

    antwort = testclient.post("/demo/testalarm")

    assert antwort.status_code == 201
    alarme = testclient.get("/alarme.json").get_json()["alarme"]
    assert [alarm["schluessel"] for alarm in alarme] == [
        "demo-pc|testalarm|1"]


def test_jeder_testalarm_hat_einen_neuen_schluessel(tmp_path):
    # Sonst würde nur der erste Klick piepen.
    testclient = baue_testclient(tmp_path, [])

    testclient.post("/demo/testalarm")
    testclient.post("/demo/testalarm")

    alarme = testclient.get("/alarme.json").get_json()["alarme"]
    assert [alarm["schluessel"] for alarm in alarme] == [
        "demo-pc|testalarm|1", "demo-pc|testalarm|2"]


def test_testalarm_kommt_nach_echten_alarmen(tmp_path):
    clients = [mock_client("srv-1", [messung(festplatte_prozent=95.5)])]
    testclient = baue_testclient(tmp_path, clients)

    testclient.post("/demo/testalarm")

    alarme = testclient.get("/alarme.json").get_json()["alarme"]
    assert [alarm["rechnername"] for alarm in alarme] == ["srv-1", "demo-pc"]


def test_testalarm_nicht_per_get(tmp_path):
    # GET darf nichts verändern. 405 heißt: Methode nicht erlaubt.
    testclient = baue_testclient(tmp_path, [])

    antwort = testclient.get("/demo/testalarm")

    assert antwort.status_code == 405
    assert testclient.get("/alarme.json").get_json() == {"alarme": []}


def test_startseite_mit_mock_zeigt_testalarm_knopf(tmp_path):
    html = baue_testclient(tmp_path, []).get("/").get_data(as_text=True)

    assert 'id="testalarm-knopf"' in html
    assert 'data-adresse="/demo/testalarm"' in html


def test_ohne_mock_daten_kein_testalarm_knopf():
    html = baue_testclient_ohne_mock().get("/").get_data(as_text=True)

    assert 'id="testalarm-knopf"' not in html
    # Der Ton-Knopf bleibt: Echte Alarme sollen weiter piepen.
    assert 'id="ton-knopf"' in html


def test_ohne_mock_daten_gibt_es_die_testalarm_adresse_nicht():
    testclient = baue_testclient_ohne_mock()

    antwort = testclient.post("/demo/testalarm")

    assert antwort.status_code == 404
    assert testclient.get("/alarme.json").get_json() == {"alarme": []}


def test_startseite_mit_mitgelieferten_mockdaten():
    app = erstelle_app(MockDatenquelle(), feste_uhr)

    html = app.test_client().get("/").get_data(as_text=True)

    tabelle = tabelleninhalt(html)
    for eintrag in MockDatenquelle().hole_clients():
        assert eintrag["rechnername"] in tabelle
