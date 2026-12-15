"""Tests für src/client/versand.py.

Statt eines echten Backends nutzen die meisten Tests einen falschen Sender:
eine Funktion, die sich die Nachrichten merkt oder einen Fehler wirft. Den
echten Weg über HTTP prüft tests/test_integration.py.
"""

import io
import json
import urllib.error

import pytest

from src.client import speicher, versand

URL = "http://backend.test.local:5001"
SCHLUESSEL = "client-schluessel-0123456789"


class FalscherSender:
    """Attrappe für messung_senden: merkt sich alles oder wirft einen Fehler."""

    def __init__(self, fehler=None):
        self.gesendet = []
        self.fehler = fehler

    def __call__(self, nachricht, backend_url, schluessel):
        if self.fehler is not None:
            raise self.fehler
        self.gesendet.append(nachricht)


def test_erfolgreich_gesendet(tmp_path):
    sender = FalscherSender()

    ergebnis = versand.messung_zustellen({"nr": 1}, URL, SCHLUESSEL, tmp_path, sender)

    assert ergebnis == versand.GESENDET
    assert sender.gesendet == [{"nr": 1}]
    assert speicher.gepufferte_dateien(tmp_path) == []


def test_backend_nicht_erreichbar_puffert(tmp_path):
    sender = FalscherSender(fehler=OSError("Verbindung abgelehnt"))

    ergebnis = versand.messung_zustellen({"nr": 1}, URL, SCHLUESSEL, tmp_path, sender)

    assert ergebnis == versand.GEPUFFERT
    assert len(speicher.gepufferte_dateien(tmp_path)) == 1


def test_abgelehnte_messung_wird_nicht_gepuffert(tmp_path):
    sender = FalscherSender(fehler=versand.MessungAbgelehnt("HTTP 400"))

    ergebnis = versand.messung_zustellen({"nr": 1}, URL, SCHLUESSEL, tmp_path, sender)

    assert ergebnis == versand.ABGELEHNT
    assert speicher.gepufferte_dateien(tmp_path) == []


def test_puffer_wird_zuerst_und_in_reihenfolge_nachgesendet(tmp_path):
    speicher.messung_puffern({"nr": 1}, tmp_path)
    speicher.messung_puffern({"nr": 2}, tmp_path)
    sender = FalscherSender()

    ergebnis = versand.messung_zustellen({"nr": 3}, URL, SCHLUESSEL, tmp_path, sender)

    assert ergebnis == versand.GESENDET
    assert sender.gesendet == [{"nr": 1}, {"nr": 2}, {"nr": 3}]
    assert speicher.gepufferte_dateien(tmp_path) == []


def test_kaputte_datei_im_puffer_wird_verworfen(tmp_path):
    (tmp_path / "messung-00000000-kaputt.json").write_text("{", encoding="utf-8")
    sender = FalscherSender()

    versand.messung_zustellen({"nr": 1}, URL, SCHLUESSEL, tmp_path, sender)

    assert sender.gesendet == [{"nr": 1}]
    assert speicher.gepufferte_dateien(tmp_path) == []


class FalscheAntwort:
    """Attrappe für die Antwort von urlopen (wird mit "with" benutzt)."""

    status = 201

    def __enter__(self):
        return self

    def __exit__(self, *fehler_info):
        return False


def test_senden_schickt_json_und_schluessel(monkeypatch):
    anfragen = []

    def falsches_urlopen(anfrage, timeout):
        anfragen.append(anfrage)
        return FalscheAntwort()

    monkeypatch.setattr(versand.urllib.request, "urlopen", falsches_urlopen)

    assert versand.messung_senden({"nr": 1}, URL + "/", SCHLUESSEL) == 201

    anfrage = anfragen[0]
    assert anfrage.full_url == URL + "/messwerte"
    assert anfrage.get_method() == "POST"
    assert anfrage.get_header("Authorization") == f"Bearer {SCHLUESSEL}"
    assert json.loads(anfrage.data) == {"nr": 1}


def test_ohne_schluessel_wird_gar_nicht_erst_gesendet():
    with pytest.raises(OSError, match="client_schluessel"):
        versand.messung_senden({"nr": 1}, URL, None)


def http_fehler(code):
    """Baut einen HTTPError, wie urlopen ihn bei einer Fehlerantwort wirft."""
    inhalt = io.BytesIO(b'{"fehler": ["Beispiel"]}')
    return urllib.error.HTTPError(URL, code, "Fehler", {}, inhalt)


@pytest.mark.parametrize("code, erwarteter_fehler", [
    (400, versand.MessungAbgelehnt),   # Messung ungültig: verwerfen
    (401, OSError),                    # Schlüssel falsch: puffern
    (503, OSError),                    # Datenbank weg: puffern
])
def test_http_fehler_werden_richtig_eingeordnet(monkeypatch, code, erwarteter_fehler):
    def falsches_urlopen(anfrage, timeout):
        raise http_fehler(code)

    monkeypatch.setattr(versand.urllib.request, "urlopen", falsches_urlopen)

    with pytest.raises(erwarteter_fehler, match=str(code)):
        versand.messung_senden({"nr": 1}, URL, SCHLUESSEL)
