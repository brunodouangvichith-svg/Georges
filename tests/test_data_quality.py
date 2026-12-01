"""Contrôles de qualité des barres OHLCV : purs, sans DB ni réseau."""

import pandas as pd

from ingestion.data_quality import check_bars

NOW = pd.Timestamp("2026-12-01", tz="UTC")


def bars(rows, start="2026-11-24"):
    idx = pd.date_range(start, periods=len(rows), freq="D", tz="UTC")
    return pd.DataFrame(rows, columns=["open", "high", "low", "close", "volume"], index=idx)


GOOD = (10.0, 11.0, 9.5, 10.5, 1000)


def test_clean_data_passes_untouched():
    clean, issues = check_bars(bars([GOOD, GOOD, GOOD]), now=NOW)
    assert len(clean) == 3 and issues == {}


def test_rejects_impossible_bars_and_counts_each_kind():
    df = bars(
        [
            GOOD,
            (0.0, 11.0, 9.5, 10.5, 1000),  # prix nul
            (10.0, 9.0, 11.0, 10.0, 1000),  # high < low
            (14.0, 11.0, 9.5, 10.5, 1000),  # open hors bornes
            (10.0, 11.0, 9.5, 10.5, -5),  # volume négatif
        ]
    )
    clean, issues = check_bars(df, now=NOW)
    assert len(clean) == 1
    assert issues == {"non_positive_price": 1, "high_below_low": 1, "price_outside_range": 1, "negative_volume": 1}


def test_tolerates_tiny_rounding_overshoot():
    clean, issues = check_bars(bars([(11.05, 11.0, 9.5, 10.5, 1000)]), now=NOW)  # open 0,45 % au-dessus de high
    assert len(clean) == 1 and issues == {}


def test_dedups_timestamps_keeping_last_and_drops_future():
    df = bars([GOOD, (10.0, 11.0, 9.5, 10.9, 1000)])
    df = pd.concat([df, df.iloc[[0]].set_axis([df.index[1]])])  # même ts que la 2e barre
    future = bars([GOOD], start="2026-12-20")
    clean, issues = check_bars(pd.concat([df, future]).sort_index(), now=NOW)
    assert issues == {"duplicate_ts": 1, "future_ts": 1}
    assert len(clean) == 2
    assert clean.iloc[1]["close"] == 10.5  # le dernier doublon gagne


def test_flags_stale_last_bar_without_dropping():
    clean, issues = check_bars(bars([GOOD, GOOD], start="2026-11-01"), now=NOW)
    assert len(clean) == 2 and issues == {"stale_last_bar": 1}


def test_empty_frame():
    clean, issues = check_bars(bars([]), now=NOW)
    assert clean.empty and issues == {}
