"""
Family 5 — ML classifier gate.

Direction rule (explicit, mechanical, logged per variant):
  A logistic-regression classifier is retrained every retrain_every bars on
  the trailing lookback_bars of (feature, label) pairs, where label = 1 if
  close horizon bars later is higher, else 0. All training rows use labels
  that are already resolved as of the retrain point (label at row t needs
  close[t+horizon], so only rows with t+horizon < retrain point are used) —
  no future information crosses into a fit.
    predicted P(up) >= confidence_threshold        -> LONG
    predicted P(up) <= (1 - confidence_threshold)  -> SHORT
    otherwise                                       -> no trade
  Long and short use the identical probability threshold, mirrored around
  0.5 — no asymmetric confidence bar between sides.

This retrains independently within whatever slice of data it's given
(each walk-forward OOS window is a standalone slice — see
research/dca_bidirectional_screen/engine.py's docstring on why sweep.py's
IS/OOS calling convention means state can't be shared across windows). The
first lookback_bars of every window are a warm-up period with no signal.

Exit: fixed time exit at horizon bars (matches what the label predicts).
Single-unit position only — no averaging in, no pyramiding.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _indicators import rsi, atr_pct, zscore  # noqa: E402

DIRECTION_RULE = (
    "Long only when the rolling-retrained classifier's P(up) >= confidence_threshold. "
    "Short only when P(up) <= (1 - confidence_threshold). Identical threshold, "
    "mirrored around 0.5, for both sides."
)

PARAM_GRID = {
    "lookback_bars": [480, 720, 1440],
    "retrain_every": [168],
    "horizon": [6, 12, 24, 48],
    "confidence_threshold": [0.55, 0.60, 0.65],
    "rsi_period": [14],
}


def _features(df: pd.DataFrame) -> np.ndarray:
    ret1 = df["close"].pct_change(1)
    ret4 = df["close"].pct_change(4)
    r = rsi(df["close"], 14)
    a = atr_pct(df, 14)
    vz = zscore(df["volume"], 50)
    feat = pd.concat([ret1, ret4, r, a, vz], axis=1)
    return feat.to_numpy(dtype=float)


def positions(df: pd.DataFrame, **params) -> pd.Series:
    lookback = int(params["lookback_bars"])
    retrain_every = int(params["retrain_every"])
    horizon = int(params["horizon"])
    conf = float(params["confidence_threshold"])

    closes = df["close"].values
    n = len(df)
    X = _features(df)

    fwd_ret = df["close"].shift(-horizon) / df["close"] - 1.0
    y_all = (fwd_ret > 0).astype(float).to_numpy()
    label_resolved = np.zeros(n, dtype=bool)
    label_resolved[: n - horizon] = True

    pos = [0] * n
    side = entry_bar = None
    model = None
    next_retrain = lookback

    for i in range(n):
        c = closes[i]

        if side is not None:
            if (i - entry_bar) >= horizon:
                side = entry_bar = None
            else:
                pos[i] = side
                continue

        if i < lookback:
            continue

        if i >= next_retrain:
            train_end = i - horizon  # last row whose label is resolved as of bar i
            train_start = max(0, train_end - lookback)
            if train_end - train_start >= 50:
                Xtr = X[train_start:train_end]
                ytr = y_all[train_start:train_end]
                valid = ~np.isnan(Xtr).any(axis=1) & label_resolved[train_start:train_end]
                Xtr, ytr = Xtr[valid], ytr[valid]
                if len(Xtr) >= 50 and len(np.unique(ytr)) == 2:
                    m = LogisticRegression(max_iter=200)
                    m.fit(Xtr, ytr)
                    model = m
            next_retrain = i + retrain_every

        if model is None or np.isnan(X[i]).any():
            continue

        p_up = float(model.predict_proba(X[i : i + 1])[0, 1])
        raw = 0
        if p_up >= conf:
            raw = 1
        elif p_up <= (1.0 - conf):
            raw = -1

        if raw != 0:
            side = raw
            entry_bar = i
            pos[i] = side

    return pd.Series(pos, index=df.index, dtype=int)
