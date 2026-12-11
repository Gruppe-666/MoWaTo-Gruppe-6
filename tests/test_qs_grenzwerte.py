import pytest
from src.client.alarm import pruefe_wert


@pytest.mark.parametrize("wert, erwartet", [
    (79, "ok"),
    (80, "ok"),
    (81, "soft"),
    (89, "soft"),
    (90, "soft"),
    (91, "hard"),
])
def test_grenzwerte(wert, erwartet):
    assert pruefe_wert(wert, 80, 90) == erwartet
