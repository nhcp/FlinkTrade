"""
Generates variants.py's literal contents. Not part of the run path.

Two blocks:
  Block A (broad, ~140) — deterministic stratified sample over the full
    expanded atr_volatility.PARAM_GRID with cooldown_bars restricted to
    {0, 72, 168} (light-to-moderate throttle folded in as ordinary
    parameter diversity). This is the "wider parameter range" sweep.
  Block B (frequency isolation, 40) — 8 fixed base signal-parameter combos
    (drawn from the parent screen's best/worst performers plus new
    long-channel points the parent grid never tested) each crossed with
    the FULL cooldown_bars range {0, 72, 168, 336, 720}. Holding every
    signal parameter fixed and varying only cooldown_bars isolates
    transaction-cost bleed from signal quality: any Sharpe/drawdown
    improvement as cooldown increases, within one base combo, cannot be
    explained by the breakout rule getting "smarter" -- cooldown_bars
    does not touch what counts as a breakout, only how often the strategy
    is allowed to act on one.

Same sampling method as ../families/generate_variants.py (pure function of
the grid, no randomness, no fitting).
"""
import importlib.util
import itertools
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load_family():
    spec = importlib.util.spec_from_file_location("atr_volatility", HERE / "atr_volatility.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def stratified_picks(grid: dict, n: int) -> list:
    keys = sorted(grid.keys())
    combos = [dict(zip(keys, c)) for c in itertools.product(*[grid[k] for k in keys])]
    total = len(combos)
    if total <= n:
        return combos
    stride = total / n
    idxs = sorted(set(int(i * stride) for i in range(n)))
    i = 0
    while len(idxs) < n:
        cand = idxs[-1] + 1 + i
        if cand < total and cand not in idxs:
            idxs.append(cand)
            idxs = sorted(set(idxs))
        i += 1
    return [combos[i] for i in idxs[:n]]


N_BLOCK_A = 140

BASE_COMBOS_BLOCK_B = [
    # BC1 -- ATV15-like (parent screen's best performer: +0.298 Sharpe)
    dict(atr_period=14, channel_period=100, vol_ma_period=50, expansion_mult=1.1, sl_mult=1.5, tp_mult=4.0, time_exit_bars=168),
    # BC2 -- ATV17-like (parent's #2: +0.123 Sharpe)
    dict(atr_period=14, channel_period=100, vol_ma_period=100, expansion_mult=1.3, sl_mult=1.5, tp_mult=2.0, time_exit_bars=168),
    # BC3 -- ATV19-like (parent's #5: +0.019 Sharpe)
    dict(atr_period=14, channel_period=100, vol_ma_period=100, expansion_mult=1.5, sl_mult=1.5, tp_mult=3.0, time_exit_bars=72),
    # BC4 -- ATV01-like (parent's worst performer: -0.446 Sharpe, 1547 trades)
    dict(atr_period=14, channel_period=20, vol_ma_period=50, expansion_mult=1.1, sl_mult=1.5, tp_mult=2.0, time_exit_bars=72),
    # BC5 -- extreme long channel, new (parent's grid stopped at 100)
    dict(atr_period=14, channel_period=200, vol_ma_period=100, expansion_mult=1.3, sl_mult=2.0, tp_mult=4.0, time_exit_bars=336),
    # BC6 -- longest channel + strictest vol filter, new
    dict(atr_period=21, channel_period=300, vol_ma_period=150, expansion_mult=1.8, sl_mult=2.5, tp_mult=5.0, time_exit_bars=336),
    # BC7 -- short ATR lookback, moderate channel, new
    dict(atr_period=7, channel_period=55, vol_ma_period=50, expansion_mult=1.3, sl_mult=2.0, tp_mult=3.0, time_exit_bars=168),
    # BC8 -- no vol-expansion filter (expansion_mult=1.0), new
    dict(atr_period=14, channel_period=89, vol_ma_period=100, expansion_mult=1.0, sl_mult=2.0, tp_mult=3.0, time_exit_bars=168),
]
COOLDOWN_LEVELS = [0, 72, 168, 336, 720]


if __name__ == "__main__":
    mod = _load_family()
    grid_a = dict(mod.PARAM_GRID)
    grid_a["cooldown_bars"] = [0, 72, 168]
    picks_a = stratified_picks(grid_a, N_BLOCK_A)
    print(f"Block A: grid={len(list(itertools.product(*grid_a.values())))} picked={len(picks_a)}")
    print(f"Block B: {len(BASE_COMBOS_BLOCK_B)} base combos x {len(COOLDOWN_LEVELS)} cooldown levels = "
          f"{len(BASE_COMBOS_BLOCK_B) * len(COOLDOWN_LEVELS)}")
