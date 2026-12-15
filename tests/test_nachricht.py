"""Tests für src/client/nachricht.py."""

import pytest

from src.backend.pruefung import pruefe_messung
from src.client import nachricht


def test_vollste_festplatte_zaehlt(beispiel_messwerte):
    assert nachricht.hoechste_festplattenbelegung(
        beispiel_messwerte["festplatten"]) == 85.0


def test_ohne_festplatte_gibt_es_einen_fehler():
    with pytest.raises(ValueError):
        nachricht.hoechste_festplattenbelegung([])


def test_nachricht_hat_die_flachen_felder_der_api(beispiel_messwerte):
    ergebnis = nachricht.nachricht_bauen(beispiel_messwerte, "pc-labor-01")

    assert ergebnis["client_id"] == "pc-labor-01"
    assert ergebnis["rechnername"] == "pc-test"
    assert ergebnis["festplatte_prozent"] == 85.0
    assert ergebnis["prozessanzahl"] == 120
    assert ergebnis["cpu_prozent"] == 35.0
    assert ergebnis["ram_prozent"] == 62.5
    assert ergebnis["temperatur_grad"] == 55.0
    assert ergebnis["details"] is beispiel_messwerte


@pytest.mark.parametrize("cpu_grad", [55.0, None])
def test_backend_akzeptiert_die_nachricht(beispiel_messwerte, cpu_grad):
    # Vertragstest: Die Prüfung des Backends darf nichts zu meckern haben.
    # Ändert jemand das Format auf einer Seite, wird dieser Test rot.
    beispiel_messwerte["temperatur"]["cpu_grad"] = cpu_grad
    ergebnis = nachricht.nachricht_bauen(beispiel_messwerte, "pc-labor-01")
    assert pruefe_messung(ergebnis) == []
