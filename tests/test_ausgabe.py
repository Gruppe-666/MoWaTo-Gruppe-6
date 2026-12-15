"""Tests für src/client/ausgabe.py."""

import pytest

from src.client.ausgabe import dauer_formatieren, lesbar_formatieren


@pytest.mark.parametrize("sekunden, text", [
    (59, "0 Minuten"),
    (60, "1 Minute"),
    (3 * 3600 + 5 * 60, "3 Stunden, 5 Minuten"),
    (86400 + 3600 + 60, "1 Tag, 1 Stunde, 1 Minute"),
])
def test_dauer_formatieren(sekunden, text):
    assert dauer_formatieren(sekunden) == text


def test_negative_dauer_ist_fehler():
    with pytest.raises(ValueError):
        dauer_formatieren(-1)


def test_lesbare_ausgabe_enthaelt_die_wichtigsten_werte(beispiel_messwerte):
    text = lesbar_formatieren(beispiel_messwerte)

    assert "pc-test" in text
    assert "CPU:         35.0 %" in text
    assert "/daten: 85.0 % belegt" in text
    assert "55.0 °C" in text
    assert "rechner (PID 7): 12.5 %" in text
    assert "anna seit" in text
    assert "Akku" not in text


def test_lesbare_ausgabe_ohne_temperatur(beispiel_messwerte):
    beispiel_messwerte["temperatur"] = {
        "cpu_grad": None, "werte": [], "hinweis": "kein Sensor"}

    assert "unbekannt (kein Sensor)" in lesbar_formatieren(beispiel_messwerte)
