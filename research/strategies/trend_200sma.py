"""
200-day SMA trend-following strategy.

Signal: long (1) when close > SMA(200), flat (0) otherwise.
No short positions.

Ported from research/reference/trend_test.py.
"""

import pandas as pd


def positions(df: pd.DataFrame) -> pd.Series:
    """
    Return target position for each bar: 1 (long) or 0 (flat).

    SMA(200) is computed from close prices up to each row — no lookahead.
    The first 199 bars have NaN SMA and return 0 (flat).  The harness
    shifts this series by 1 bar before applying returns.
    """
    sma200 = df["close"].rolling(200).mean()
    return (df["close"] > sma200).astype(int)
