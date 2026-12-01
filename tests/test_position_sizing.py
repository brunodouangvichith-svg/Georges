"""Dimensionnement de position et pyramidage : purs, sans DB."""

import pytest

from engine.position_sizing import pyramid_plan, size_position


def test_risk_based_quantity():
    # 100 000 € de capital, 1 % de risque = 1 000 €, 5 € de risque par action => 200 actions
    s = size_position(100_000, entry_price=50.0, stop_loss=45.0, risk_pct=1.0, max_position_pct=50.0)
    assert s["quantity"] == 200
    assert s["risk_amount"] == 1000.0
    assert s["amount"] == 10_000.0
    assert s["capped"] is False


def test_position_cap_limits_a_tight_stop():
    # stop très serré (0,10 €) donnerait 10 000 actions ; plafond 20 % = 20 000 € = 400 actions à 50 €
    s = size_position(100_000, 50.0, 49.9, risk_pct=1.0, max_position_pct=20.0)
    assert s["quantity"] == 400
    assert s["capped"] is True
    assert s["risk_amount"] <= 1000.0


def test_short_decision_uses_absolute_distance():
    assert size_position(100_000, 50.0, 55.0, 1.0, 50.0)["quantity"] == 200


@pytest.mark.parametrize("capital, entry, stop, risk", [(0, 50, 45, 1), (1000, 0, 45, 1), (1000, 50, 50, 1), (1000, 50, 45, 0), (1000, 50, 45, 150)])
def test_rejects_unusable_inputs(capital, entry, stop, risk):
    with pytest.raises(ValueError):
        size_position(capital, entry, stop, risk_pct=risk)


def test_pyramid_tranches_sum_to_quantity_and_trigger_at_r_multiples():
    plan = pyramid_plan(entry_price=50.0, stop_loss=45.0, quantity=101, bullish=True)
    assert sum(t["quantity"] for t in plan) == 101
    assert [t["trigger_price"] for t in plan] == [50.0, 55.0, 60.0]
    assert plan[0]["stop_after"] == 45.0
    assert all(t["stop_after"] == 50.0 for t in plan[1:])  # après une tranche gagnante, stop au point mort
    sizes = [t["quantity"] for t in plan]
    assert sizes == sorted(sizes, reverse=True)  # tranches décroissantes


def test_pyramid_bearish_triggers_go_down_and_tiny_quantity_skips_empty_tranches():
    plan = pyramid_plan(50.0, 55.0, 1, bullish=False)
    assert [t["quantity"] for t in plan] == [1]
    assert pyramid_plan(50.0, 55.0, 10, bullish=False)[1]["trigger_price"] == 45.0
