import pytest

from src.common.levels import check_value


@pytest.mark.parametrize("value, expected", [
    (79, "ok"),
    (80, "ok"),
    (81, "soft"),
    (89, "soft"),
    (90, "soft"),
    (91, "hard"),
])
def test_limits(value, expected):
    assert check_value(value, 80, 90) == expected
