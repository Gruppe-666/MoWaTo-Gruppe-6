from datetime import datetime

import pytest

from src.backend import aufraeumen
from src.backend.aufraeumen import main, raeume_auf
from src.backend.datenbank import DatenbankNichtErreichbar

JETZT = datetime(2026, 12, 15, 3, 0, 0)


def feste_uhr():
    """Attrappe für die Uhr: gibt immer JETZT zurück."""
    return JETZT


class FalscherSpeicher:
    """Merkt sich, womit loesche_alte_messungen aufgerufen wurde."""

    def __init__(self, verbindungs_url="", geloescht=3):
        self.verbindungs_url = verbindungs_url
        self.geloescht = geloescht
        self.aufrufe = []

    def loesche_alte_messungen(self, tage, jetzt):
        self.aufrufe.append((tage, jetzt))
        return self.geloescht


def test_raeume_auf_gibt_tage_und_zeit_weiter():
    speicher = FalscherSpeicher()

    meldung = raeume_auf(speicher, 30, JETZT)

    assert speicher.aufrufe == [(30, JETZT)]
    assert meldung == "3 Messungen gelöscht, die älter als 30 Tage waren."


def test_main_nutzt_die_einstellungen_aus_der_umgebung(monkeypatch, capsys):
    erzeugte = []

    def baue_speicher(url):
        speicher = FalscherSpeicher(url, geloescht=0)
        erzeugte.append(speicher)
        return speicher

    # main baut den PostgresSpeicher selbst. Wir ersetzen ihn für den Test.
    monkeypatch.setattr(aufraeumen, "PostgresSpeicher", baue_speicher)

    main({"MOWATO_DATENBANK_URL": "postgresql://test.local/x",
          "MOWATO_AUFBEWAHRUNG_TAGE": "90"}, uhr=feste_uhr)

    assert erzeugte[0].verbindungs_url == "postgresql://test.local/x"
    assert erzeugte[0].aufrufe == [(90, JETZT)]
    assert "0 Messungen gelöscht" in capsys.readouterr().out


def test_main_ohne_datenbank_url_endet_mit_fehler():
    with pytest.raises(SystemExit, match="MOWATO_DATENBANK_URL fehlt"):
        main({}, uhr=feste_uhr)


def test_main_ohne_datenbank_endet_mit_fehler(monkeypatch):
    class NichtErreichbar:
        def __init__(self, url):
            pass

        def loesche_alte_messungen(self, tage, jetzt):
            raise DatenbankNichtErreichbar("Verbindung verweigert")

    monkeypatch.setattr(aufraeumen, "PostgresSpeicher", NichtErreichbar)

    with pytest.raises(SystemExit, match="Verbindung verweigert"):
        main({"MOWATO_DATENBANK_URL": "postgresql://test.local/x"},
             uhr=feste_uhr)
