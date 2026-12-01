"""Contrôles de qualité des barres OHLCV avant écriture en base.

Inspiré de l'agent DataValidator du projet Gekko (horodatage dans le futur,
bougies incohérentes, doublons, données périmées), restreint à ce qui sert
ici : yfinance renvoie parfois des lignes impossibles ou dupliquées, et un
doublon de clé dans un même INSERT ... ON CONFLICT fait échouer tout le
lot du titre. Pure (pas de DB, pas de réseau).

`check_bars` renvoie les barres saines et un compte par type de problème ;
une barre rejetée n'est jamais « corrigée » : on ne fabrique pas de prix.
"""

import pandas as pd

# Les prix yfinance sont arrondis : open/close peuvent dépasser très
# légèrement high/low sans que la barre soit fausse.
CANDLE_TOLERANCE = 0.01
FUTURE_SKEW = pd.Timedelta(days=1)
STALE_AFTER = pd.Timedelta(days=7)


def check_bars(df: pd.DataFrame, now: pd.Timestamp | None = None) -> tuple[pd.DataFrame, dict[str, int]]:
    """Filtre `df` (index = horodatage, colonnes open/high/low/close/volume).
    Rejette : prix <= 0, high < low, open/close hors [low, high] au-delà de
    `CANDLE_TOLERANCE`, volume négatif, horodatage dans le futur. Les doublons
    d'horodatage sont dédupliqués (le dernier gagne). Une dernière barre vieille
    de plus de `STALE_AFTER` est signalée (`stale_last_bar`) sans rien retirer."""
    issues: dict[str, int] = {}

    def count(name: str, n: int) -> None:
        if n:
            issues[name] = n

    if df.empty:
        return df, issues

    dup = df.index.duplicated(keep="last")
    count("duplicate_ts", int(dup.sum()))
    df = df[~dup]

    tz = df.index.tz
    now = pd.Timestamp.now(tz=tz) if now is None else now
    future = df.index > now + FUTURE_SKEW
    count("future_ts", int(future.sum()))

    prices = df[["open", "high", "low", "close"]]
    non_positive = (prices <= 0).any(axis=1)
    count("non_positive_price", int(non_positive.sum()))

    inverted = df["high"] < df["low"]
    count("high_below_low", int((inverted & ~non_positive).sum()))

    tol_lo = df["low"] * (1 - CANDLE_TOLERANCE)
    tol_hi = df["high"] * (1 + CANDLE_TOLERANCE)
    outside = (
        (df["open"] < tol_lo) | (df["open"] > tol_hi) | (df["close"] < tol_lo) | (df["close"] > tol_hi)
    )
    count("price_outside_range", int((outside & ~non_positive & ~inverted).sum()))

    negative_volume = df["volume"] < 0
    count("negative_volume", int(negative_volume.sum()))

    bad = future | non_positive | inverted | outside | negative_volume
    clean = df[~bad]
    if not clean.empty and now - clean.index[-1] > STALE_AFTER:
        issues["stale_last_bar"] = 1
    return clean, issues
