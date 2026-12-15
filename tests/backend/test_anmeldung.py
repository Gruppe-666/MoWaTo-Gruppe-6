from src.backend.anmeldung import ist_schluessel_gueltig, schluessel_aus_header

SCHLUESSEL = "test-schluessel-0123456789"


def test_schluessel_wird_aus_bearer_header_gelesen():
    assert schluessel_aus_header(f"Bearer {SCHLUESSEL}") == SCHLUESSEL


def test_ohne_header_gibt_es_keinen_schluessel():
    assert schluessel_aus_header(None) is None


def test_header_ohne_bearer_gibt_keinen_schluessel():
    assert schluessel_aus_header(SCHLUESSEL) is None


def test_bearer_ohne_schluessel_gibt_keinen_schluessel():
    assert schluessel_aus_header("Bearer    ") is None


def test_richtiger_schluessel_ist_gueltig():
    assert ist_schluessel_gueltig(f"Bearer {SCHLUESSEL}", SCHLUESSEL)


def test_falscher_schluessel_ist_ungueltig():
    assert not ist_schluessel_gueltig("Bearer falsch", SCHLUESSEL)


def test_fast_richtiger_schluessel_ist_ungueltig():
    assert not ist_schluessel_gueltig(f"Bearer {SCHLUESSEL}x", SCHLUESSEL)


def test_fehlender_header_ist_ungueltig():
    assert not ist_schluessel_gueltig(None, SCHLUESSEL)


def test_umlaute_im_schluessel_fuehren_nicht_zum_absturz():
    # compare_digest vergleicht Bytes; Umlaute müssen vorher kodiert werden.
    assert not ist_schluessel_gueltig("Bearer schlüssel", SCHLUESSEL)
