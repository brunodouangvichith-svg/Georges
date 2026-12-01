"""Divergences RSI : pures, séries synthétiques à segments monotones."""

from engine.exit_levels import propose_levels
from engine.patterns.divergence import detect_bearish_rsi_divergence, detect_bullish_rsi_divergence
from tests.test_patterns import make_df, path, ramp

# Baisse rapide (RSI écrasé), rebond, baisse lente jusqu'à un creux un peu plus bas (RSI moins écrasé), reprise.
BULLISH = path(ramp(130, 100, 25), ramp(100, 112, 8), ramp(112, 99, 25), ramp(99, 104, 6))
BEARISH = path(ramp(70, 100, 25), ramp(100, 88, 8), ramp(88, 101, 25), ramp(101, 96, 6))


def test_bullish_divergence_detected_with_rsi_higher_at_lower_low():
    (m,) = detect_bullish_rsi_divergence(make_df(BULLISH))
    ctx = m.context
    assert ctx["second_extreme"]["price"] < ctx["first_extreme"]["price"]
    assert ctx["rsi_second"] > ctx["rsi_first"]
    assert ctx["rsi_first"] < 50


def test_bearish_divergence_detected_with_rsi_lower_at_higher_high():
    (m,) = detect_bearish_rsi_divergence(make_df(BEARISH))
    ctx = m.context
    assert ctx["second_extreme"]["price"] > ctx["first_extreme"]["price"]
    assert ctx["rsi_second"] < ctx["rsi_first"]


def test_no_divergence_when_the_second_low_is_not_lower():
    higher_low = path(ramp(130, 100, 25), ramp(100, 112, 8), ramp(112, 103, 25), ramp(103, 108, 6))
    assert detect_bullish_rsi_divergence(make_df(higher_low)) == []


def test_no_divergence_without_confirmation_bar():
    # la dernière clôture est repartie sous le second creux : pas de retournement confirmé
    unconfirmed = path(ramp(130, 100, 25), ramp(100, 112, 8), ramp(112, 99, 25), ramp(99, 98, 6))
    assert detect_bullish_rsi_divergence(make_df(unconfirmed)) == []


def test_too_short_history_gives_no_match():
    assert detect_bullish_rsi_divergence(make_df(ramp(100, 90, 20))) == []


def test_fibonacci_take_profit_is_a_real_retracement_level():
    df = make_df(BULLISH)
    (m,) = detect_bullish_rsi_divergence(df)
    entry = float(df["close"].iloc[-1])
    tp, sl = propose_levels("Bullish RSI Divergence", m.context, entry, df)
    low, high = m.context["second_extreme"]["price"], m.context["swing_high"]
    ratios = [(tp - low) / (high - low)]
    assert any(abs(ratios[0] - r) < 1e-9 for r in (0.382, 0.5, 0.618, 0.764, 1.0))
    assert sl < low < entry < tp


def test_take_profit_falls_back_to_risk_reward_when_price_is_above_the_swing():
    ctx = {"second_extreme": {"price": 90.0}, "second_extreme_wick": 89.0, "swing_high": 100.0}
    tp, sl = propose_levels("Bullish RSI Divergence", ctx, 105.0, None)
    assert tp == 105.0 + 3.0 * (105.0 - sl)
