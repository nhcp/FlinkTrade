"""Shared indicator helpers for the 5 family modules. Not a strategy itself."""
import numpy as np
import pandas as pd


def ema(s: pd.Series, span: int) -> pd.Series:
    return s.ewm(span=span, adjust=False).mean()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    alpha = 1.0 / period
    gain = delta.clip(lower=0).ewm(alpha=alpha, adjust=False).mean()
    loss = (-delta).clip(lower=0).ewm(alpha=alpha, adjust=False).mean()
    rs = gain / loss.replace(0.0, np.nan)
    return 100.0 - 100.0 / (1.0 + rs)


def true_range(df: pd.DataFrame) -> pd.Series:
    prev = df["close"].shift(1)
    return pd.concat([
        df["high"] - df["low"],
        (df["high"] - prev).abs(),
        (df["low"] - prev).abs(),
    ], axis=1).max(axis=1)


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    return true_range(df).ewm(alpha=1.0 / period, adjust=False).mean()


def atr_pct(df: pd.DataFrame, period: int = 14) -> pd.Series:
    return atr(df, period) / df["close"] * 100.0


def roc(close: pd.Series, period: int) -> pd.Series:
    return close.pct_change(period) * 100.0


def zscore(s: pd.Series, period: int) -> pd.Series:
    m = s.rolling(period).mean()
    sd = s.rolling(period).std(ddof=0)
    return (s - m) / sd.replace(0.0, np.nan)
