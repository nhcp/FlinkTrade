"""
vrp_regime_gated — regime-gated, defined-risk volatility risk premium harvest.

Mechanism under test
---------------------
The volatility risk premium (VRP) is the well-documented tendency for
option-implied volatility to price in more variance than subsequently
realizes, on average, across most assets and most of history -- including
BTC (DVOL has averaged ~60 vol points against realized vol that is lower
most of the time; see engine.py's gap statistics). The NAIVE way to
harvest this (short vol / short variance, unconditionally, continuously,
with static unhedged or under-hedged exposure) is a well-documented
blowup risk: it wins small and often, then loses catastrophically on the
rare day realized vol gaps far above what was priced in, because a
static short-vol position's loss is unbounded in the tail and its
exposure does not shrink as danger approaches. The canonical real-world
instance is XIV / SVXY's -80%-in-a-day collapse on 2018-02-05
("Volmageddon") -- a single overnight print erased years of collected
premium. This project's own funding_carry_dn_v1 pilot (Track 5,
research/STATUS.md) found the structurally analogous failure mode in a
different risk-premium family: a continuously-held, "fully hedged in
dollar terms" carry trade was still liquidated outright on the perp leg
by a single sharp adverse move, because the hedge didn't protect against
the ACTUAL mechanism that could kill the position (a melt-up on a
non-cross-margined account). This pilot is built to not repeat either
failure mode -- see the three-part rationale below.

This is also not a rerun of rule-lab's earlier informal "VRP proxy"
(phase4_batch3.py, phase3_batch3.py, tenor-mismatched: 24h realized vol
compared against a 30-day DVOL level, then traded as a directional
fade-the-last-return signal on BTC spot with an ATR stop/target -- not
actually a short-volatility payoff of any kind, just a mean-reversion
signal that happened to be gated by an IV-RV gap threshold). This pilot
computes a properly tenor-matched 30-day realized vol against 30-day
DVOL, and its payoff is a direct variance-swap-style short-vol P&L
(engine.py), not a directional bet on spot's next return.

Three mechanisms, each targeting a specific piece of the naive failure
mode (task brief's "why should this survive where the naive version
failed"):

  1. DEFINED-RISK PAYOFF, NOT UNHEDGED DIRECTIONAL SHORT-VOL. No BTC
     options-chain data (strikes, quotes) exists anywhere on this
     machine (checked this session), so this pilot cannot backtest a
     literal short strangle/iron condor fill-by-fill. Instead it
     replicates the payoff a continuously delta-hedged short-variance
     position would earn: daily P&L proportional to (implied variance
     locked in at entry - that day's realized variance), the standard
     variance-swap decomposition of a delta-hedged option book's P&L
     (see engine.py's trade_pnl_series for the exact formula). This is
     the mechanism that removes the SPECIFIC thing that makes naive
     short-vol dangerous: an unhedged position's loss is driven by a
     discrete gap through a strike/liquidation level on a single bad
     print; a delta-hedged variance position's loss accrues smoothly as
     a function of realized-vs-implied variance and is capped further
     by mechanism 3 below.

  2. REGIME FILTER -- harvest only when the premium is unusually rich,
     not merely positive. Entry requires BOTH:
       a) gap_t = DVOL_t - RV30_t is in its own trailing 365-day top-40th
          percentile (>= 0.60) -- "the premium on offer today is richer
          than most of the last year," not just nonnegative. The naive
          version harvests indiscriminately whenever IV nominally exceeds
          RV (or even unconditionally); this restricts harvesting to
          the subset of history where the premium has historically been
          most reliable.
       b) DVOL_t <= its own trailing 90-day moving average -- a proxy for
          "vol is not currently spiking / term structure is not acutely
          backwardated." A true term-structure-contango check needs
          multiple option tenors; Deribit's DVOL is a single 30-day
          index with no public historical multi-tenor series located
          this session, so this trailing-MA comparison is a disclosed
          proxy for the same idea (avoid selling into a vol spike),
          same class of disclosed proxy as leveraged_token_rebal_v1's
          BLVT-vs-idealized-fixed-leverage-token substitution.

  3. MECHANICAL CIRCUIT BREAKER -- a defined max loss per trade. If
     trailing 7-day realized vol measured from ANY day inside an open
     trade's holding window exceeds CIRCUIT_BREAKER_MULT x the IV that
     was locked in at entry, the trade is closed immediately at that
     day's mark-to-market P&L rather than held to its full 30-day term.
     This stands in for a real defined-risk options structure's short
     strike (which caps loss mechanically, not at the trader's
     discretion) -- the same "stop harvesting the instant conditions
     turn" idea gate condition #`max_single_trade_loss_pct` and the
     named-episode stress checks in engine.py verify actually holds,
     empirically, not just in theory.

Lookahead discipline
---------------------
Every quantity used to decide entry, direction, or the circuit-breaker
check on day t uses only information available through day t's close
(gap_pctile_t, dvol_ma90_t are trailing/rolling; the circuit breaker
checks a TRAILING 7-day window ending on the current day, never a
forward-looking one). engine.py's trade simulation walks forward
bar-by-bar and only ever inspects trailing windows -- no future data
is used at decision time anywhere in this module or engine.py.
"""

import numpy as np
import pandas as pd

RV_WINDOW_DAYS = 30           # realized-vol lookback, matched to DVOL's own 30-day design tenor
GAP_PCTILE_WINDOW_DAYS = 365  # trailing window used to rank today's IV-RV gap
GAP_PCTILE_MIN_PERIODS = 180  # minimum real lookback before a trade can trigger
GAP_PCTILE_ENTRY = 0.60       # richness bar: gap must be in its own trailing top-40th percentile
DVOL_MA_WINDOW_DAYS = 90      # backwardation-avoidance proxy window
HOLD_DAYS = 30                # matches DVOL's own 30-day design tenor -- no tenor mismatch
CIRCUIT_BREAKER_MULT = 1.5    # trailing 7d RV > 1.5x IV_entry -> force-close early
CIRCUIT_BREAKER_RV_WINDOW = 7


def regime_inputs(dvol: pd.Series, btc_close: pd.Series) -> pd.DataFrame:
    """
    Build the (already lookahead-safe, purely trailing) series the entry
    rule and the engine both need: realized vol, the IV-RV gap and its
    trailing percentile rank, and the DVOL trailing moving average.
    """
    close = btc_close.reindex(dvol.index).ffill()
    logret = np.log(close).diff()
    rv = logret.rolling(RV_WINDOW_DAYS, min_periods=RV_WINDOW_DAYS).std() * np.sqrt(365) * 100
    gap = dvol - rv
    gap_pctile = gap.rolling(GAP_PCTILE_WINDOW_DAYS, min_periods=GAP_PCTILE_MIN_PERIODS).rank(pct=True)
    dvol_ma = dvol.rolling(DVOL_MA_WINDOW_DAYS, min_periods=DVOL_MA_WINDOW_DAYS).mean()
    rv7 = logret.rolling(CIRCUIT_BREAKER_RV_WINDOW, min_periods=CIRCUIT_BREAKER_RV_WINDOW).std() * np.sqrt(365) * 100
    return pd.DataFrame({
        "dvol": dvol, "close": close, "logret": logret,
        "rv30": rv, "gap": gap, "gap_pctile": gap_pctile,
        "dvol_ma90": dvol_ma, "rv7": rv7,
    })


def eligible_entry_mask(inputs: pd.DataFrame,
                         gap_pctile_entry: float = GAP_PCTILE_ENTRY) -> pd.Series:
    """True on days both regime-filter conditions hold (mechanism #2)."""
    cond_a = inputs["gap_pctile"] >= gap_pctile_entry
    cond_b = inputs["dvol"] <= inputs["dvol_ma90"]
    return (cond_a & cond_b).fillna(False)
