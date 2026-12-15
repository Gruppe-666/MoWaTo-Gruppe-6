from src.backend.pruefung import MAX_TEXTLAENGE, ist_zahl, pruefe_messung

# --- ist_zahl -------------------------------------------------------------

def test_ganze_zahl_und_kommazahl_sind_zahlen():
    assert ist_zahl(3)
    assert ist_zahl(3.5)


def test_wahrheitswert_ist_keine_zahl():
    assert not ist_zahl(True)


def test_text_und_none_sind_keine_zahlen():
    assert not ist_zahl("3")
    assert not ist_zahl(None)


# --- pruefe_messung: Normalfälle und Grenzfälle ---------------------------

def test_gueltige_messung_hat_keine_fehler(messung):
    assert pruefe_messung(messung) == []


def test_temperatur_als_zahl_ist_gueltig(messung):
    assert pruefe_messung(messung | {"temperatur_grad": 48.5}) == []


def test_prozentwerte_genau_auf_0_und_100_sind_gueltig(messung):
    grenzwerte = {"festplatte_prozent": 0, "cpu_prozent": 100,
                  "ram_prozent": 100.0}
    assert pruefe_messung(messung | grenzwerte) == []


def test_prozessanzahl_0_ist_gueltig(messung):
    assert pruefe_messung(messung | {"prozessanzahl": 0}) == []


def test_text_genau_mit_hoechstlaenge_ist_gueltig(messung):
    assert pruefe_messung(messung | {"rechnername": "x" * MAX_TEXTLAENGE}) == []


def test_zusaetzliche_felder_werden_ignoriert(messung):
    assert pruefe_messung(messung | {"neues_feld": "egal"}) == []


# --- pruefe_messung: Fehlerfälle ------------------------------------------

def test_liste_statt_objekt_ist_fehler(messung):
    assert pruefe_messung([messung]) == [
        "Die Messung muss ein JSON-Objekt sein."]


def test_fehlende_client_id_ist_fehler(messung):
    del messung["client_id"]
    assert pruefe_messung(messung) == ["client_id fehlt oder ist leer."]


def test_leerer_rechnername_ist_fehler(messung):
    assert pruefe_messung(messung | {"rechnername": "   "}) == [
        "rechnername fehlt oder ist leer."]


def test_zu_langer_text_ist_fehler(messung):
    zu_lang = "x" * (MAX_TEXTLAENGE + 1)
    assert pruefe_messung(messung | {"betriebssystem": zu_lang}) == [
        f"betriebssystem ist länger als {MAX_TEXTLAENGE} Zeichen."]


def test_cpu_ueber_100_ist_fehler(messung):
    assert pruefe_messung(messung | {"cpu_prozent": 100.1}) == [
        "cpu_prozent muss eine Zahl von 0 bis 100 sein."]


def test_negativer_ram_ist_fehler(messung):
    assert pruefe_messung(messung | {"ram_prozent": -1}) == [
        "ram_prozent muss eine Zahl von 0 bis 100 sein."]


def test_prozentwert_als_text_ist_fehler(messung):
    assert pruefe_messung(messung | {"festplatte_prozent": "72"}) == [
        "festplatte_prozent muss eine Zahl von 0 bis 100 sein."]


def test_prozentwert_als_wahrheitswert_ist_fehler(messung):
    assert pruefe_messung(messung | {"cpu_prozent": True}) == [
        "cpu_prozent muss eine Zahl von 0 bis 100 sein."]


def test_prozessanzahl_mit_komma_ist_fehler(messung):
    assert pruefe_messung(messung | {"prozessanzahl": 180.5}) == [
        "prozessanzahl muss eine ganze Zahl ab 0 sein."]


def test_negative_prozessanzahl_ist_fehler(messung):
    assert pruefe_messung(messung | {"prozessanzahl": -1}) == [
        "prozessanzahl muss eine ganze Zahl ab 0 sein."]


def test_fehlende_temperatur_ist_fehler(messung):
    del messung["temperatur_grad"]
    assert pruefe_messung(messung) == [
        "temperatur_grad fehlt (null ist erlaubt)."]


def test_temperatur_als_text_ist_fehler(messung):
    assert pruefe_messung(messung | {"temperatur_grad": "heiß"}) == [
        "temperatur_grad muss eine Zahl oder null sein."]


def test_fehlender_zeitpunkt_ist_fehler(messung):
    del messung["zeitpunkt"]
    assert pruefe_messung(messung) == ["zeitpunkt fehlt."]


def test_zeitpunkt_als_zahl_ist_fehler(messung):
    fehler = pruefe_messung(messung | {"zeitpunkt": 1765357200})
    assert fehler == ["zeitpunkt muss ein Text sein, z. B. 2026-12-10T09:00:00."]


def test_kein_datum_ist_fehler(messung):
    fehler = pruefe_messung(messung | {"zeitpunkt": "gestern"})
    assert len(fehler) == 1
    assert "kein gültiges Datum" in fehler[0]


def test_zeitpunkt_mit_zeitzone_ist_fehler(messung):
    fehler = pruefe_messung(messung | {"zeitpunkt": "2026-12-10T09:00:00+01:00"})
    assert fehler == ["zeitpunkt darf (noch) keine Zeitzone enthalten."]


def test_alle_fehler_werden_gesammelt():
    fehler = pruefe_messung({})
    # 3 Textfelder + Zeitpunkt + 3 Prozentfelder + Prozessanzahl + Temperatur
    assert len(fehler) == 9
