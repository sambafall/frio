import pytest

from frio.scenario import variation_mw


def test_scenario():
    assert variation_mw(-20, 10, 7, 10) == pytest.approx(66)
    assert variation_mw(-20, 18, 12) == 60
    assert variation_mw(-20, 20, 16) == 0
    assert variation_mw(-20, 5, 6) == -20
