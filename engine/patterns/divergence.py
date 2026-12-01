"""Divergences RSI haussière/baissière — George_AnalyseTechnique_Kabbaj_Synthese.md §4.

Le prix et l'RSI ne disent plus la même chose : le prix fait un nouveau creux
(plus bas) mais l'RSI fait un creux plus haut = l'élan baissier s'essouffle
(divergence haussière) ; le miroir au sommet (divergence baissière). Comme le
Golden Cross, ce n'est pas une figure géométrique sur chandeliers mais une
comparaison entre le prix et une série dérivée (RSI).

Détection sur la série de clôtures (l'RSI est lui-même calculé sur les
clôtures, la comparaison est donc faite sur la même série) :
- les deux derniers extrema locaux (`local_minima_idx`/`local_maxima_idx`)
  doivent être espacés de `MIN_SEPARATION` à `MAX_SEPARATION` barres, le
  second se situant dans les `RECENT_BARS` dernières barres ;
- prix : second creux inférieur au premier d'au moins `MIN_PRICE_MOVE` ;
- RSI : second creux supérieur au premier d'au moins `MIN_RSI_MOVE` points,
  et le premier creux sous la zone neutre (50) — sans cela l'RSI n'a jamais
  été "survendu" et la divergence ne signifie rien ;
- confirmation : la dernière clôture est repartie dans le sens du retournement.

Limite assumée : `rsi_confirmation` (4ᵉ facteur de `confidence_score`) lit
aussi l'RSI, donc compte en partie la même information que la divergence ;
c'est atténué par `geometry_quality`, qui mesure l'écart d'RSI lui-même.
"""

import pandas as pd

from engine.confidence import confidence_score, macd_confirmation, rsi_confirmation, trend_alignment, volume_confirmation
from engine.patterns.common import (
    PatternMatch,
    local_maxima_idx,
    local_minima_idx,
    macd,
    prominence_score,
    relative_diff,
    rsi,
)

RECENT_BARS = 10
MIN_SEPARATION = 5
MAX_SEPARATION = 60
MIN_PRICE_MOVE = 0.005  # 0,5 % entre les deux extrema de prix
MIN_RSI_MOVE = 2.0  # points d'RSI entre les deux extrema
RSI_SCORE_REFERENCE = 10.0  # écart d'RSI qui vaut une qualité de 1.0 (atteinte à 2x)
RSI_NEUTRAL = 50.0
MIN_BARS = 40


def _macd_line_at_last(close) -> float | None:
    """Même helper que les autres modules de `engine/patterns/`."""
    macd_line, _, _ = macd(close)
    value = macd_line.iloc[-1]
    return None if pd.isna(value) else float(value)


def _divergence(df, bullish: bool) -> list[PatternMatch]:
    close = df["close"]
    if len(close) < MIN_BARS:
        return []
    rsi_values = rsi(close)
    extrema = local_minima_idx(close) if bullish else local_maxima_idx(close)
    if len(extrema) < 2:
        return []
    a, b = int(extrema[-2]), int(extrema[-1])
    last = len(close) - 1
    if not (MIN_SEPARATION <= b - a <= MAX_SEPARATION) or last - b > RECENT_BARS:
        return []
    rsi_a, rsi_b = rsi_values.iloc[a], rsi_values.iloc[b]
    if pd.isna(rsi_a) or pd.isna(rsi_b):
        return []
    price_a, price_b = float(close.iloc[a]), float(close.iloc[b])

    if bullish:
        diverges = price_b < price_a * (1 - MIN_PRICE_MOVE) and rsi_b > rsi_a + MIN_RSI_MOVE and rsi_a < RSI_NEUTRAL
        confirmed = close.iloc[-1] > price_b
        swing = float(df["high"].iloc[a : b + 1].max())  # sommet du rebond entre les deux creux
        extreme_key, swing_key = "low", "swing_high"
    else:
        diverges = price_b > price_a * (1 + MIN_PRICE_MOVE) and rsi_b < rsi_a - MIN_RSI_MOVE and rsi_a > RSI_NEUTRAL
        confirmed = close.iloc[-1] < price_b
        swing = float(df["low"].iloc[a : b + 1].min())
        extreme_key, swing_key = "high", "swing_low"
    if not (diverges and confirmed):
        return []

    geometry_quality = prominence_score(abs(float(rsi_b - rsi_a)), RSI_SCORE_REFERENCE)
    volume_conf = volume_confirmation(df["volume"], last)
    trend_conf = trend_alignment(close, bullish=bullish)
    rsi_conf = rsi_confirmation(close, last, bullish=bullish)
    macd_conf = macd_confirmation(close, last, bullish=bullish)
    extreme_b = float(df[extreme_key].iloc[b])  # mèche extrême du 2ᵉ extremum, base du stop

    return [
        PatternMatch(
            pattern_type="Bullish RSI Divergence" if bullish else "Bearish RSI Divergence",
            detected_at=df.index[-1],
            confidence=confidence_score(geometry_quality, volume_conf, trend_conf, rsi_conf, macd_conf),
            context={
                "first_extreme": {"index": a, "price": price_a},
                "second_extreme": {"index": b, "price": price_b},
                "second_extreme_wick": extreme_b,
                swing_key: swing,
                "rsi_first": float(rsi_a),
                "rsi_second": float(rsi_b),
                "rsi_14": float(rsi_values.iloc[-1]) if not pd.isna(rsi_values.iloc[-1]) else None,
                "macd_line": _macd_line_at_last(close),
                "price_gap_pct": round(float(relative_diff(price_a, price_b)), 4),
                "geometry_quality": round(float(geometry_quality), 3),
                "volume_confirmation": round(float(volume_conf), 3),
                "trend_alignment": round(float(trend_conf), 3),
                "rsi_confirmation": round(float(rsi_conf), 3),
                "macd_confirmation": round(float(macd_conf), 3),
            },
        )
    ]


def detect_bullish_rsi_divergence(df) -> list[PatternMatch]:
    return _divergence(df, bullish=True)


def detect_bearish_rsi_divergence(df) -> list[PatternMatch]:
    return _divergence(df, bullish=False)
