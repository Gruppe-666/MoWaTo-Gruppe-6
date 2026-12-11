import pytest

from src.client.aktivitaetszeit import (
    dauer_formatieren,
    laufzeit_ermitteln,
)


def test_laufzeit_zwischen_start_und_aktueller_zeit():
    laufzeit = laufzeit_ermitteln(
        startzeit_sekunden=100,
        aktuellezeit_sekunden=460,
    )

    assert laufzeit == 360


def test_laufzeit_in_tagen_stunden_minuten_sekunden_formatieren():
    dauer = dauer_formatieren(93784)

    assert dauer == "1 Tag, 2 Stunden, 3 Minuten, 4 Sekunden"


def test_aktuelle_zeit_darf_nicht_vor_startzeit_liegen():
    with pytest.raises(ValueError):
        laufzeit_ermitteln(
            startzeit_sekunden=500,
            aktuellezeit_sekunden=100,
        )
