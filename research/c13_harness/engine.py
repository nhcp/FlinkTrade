"""
C-13 asymmetric dip-entry — reconstructed birth-certificate backtest engine.

Faithful replication of the rule encoded in c13_daemon.py's "Birth-certificate
parameters (DO NOT CHANGE)" block. Nothing here is fitted; every threshold is
copied verbatim from the live daemon. See docs/research-pipeline.md, "C-13
dip-entry — birth-certificate backtest reconstruction" for the full
pre-registration, including the one real ambiguity (stop-check resolution)
this engine resolves by reporting both a `close` and a `low` variant rather
than picking one silently.

Research/paper only. Never touches c13-paper-trade/, its daemon, or its
live database.
"""
from dataclasses import dataclass
import pandas as pd

ADD_DROP = 0.02
EXIT_PROFIT = 0.02
STOP_LOSS = 0.03
MAX_DAYS = 10
COST_PER_UNIT = 0.0025


@dataclass
class Round:
    round_num: int
    open_date: pd.Timestamp
    open_price: float
    units: int
    addon_fired: bool
    addon_date: pd.Timestamp
    addon_price: float
    avg_entry: float
    close_date: pd.Timestamp
    close_price: float
    exit_reason: str
    days_elapsed: int
    gross_pnl: float
    net_pnl: float


def simulate(df: pd.DataFrame, stop_mode: str) -> list:
    """
    df: daily OHLC, columns [time, open, high, low, close], sorted ascending.
    stop_mode: "close" (birth-certificate-faithful, checks close only) or
               "low" (live-realistic, checks the day's low, fills at the
               stop threshold price).

    Replicates c13_daemon.py's daily_close_logic() exactly for addon/profit/
    force (same check order, same thresholds, same one-shot addon, same
    2-unit hard cap, same "no reopen same day a round closes" rule) and adds
    a stop check at the chosen resolution — see module docstring.
    """
    if stop_mode not in ("close", "low"):
        raise ValueError(f"stop_mode must be 'close' or 'low', got {stop_mode!r}")

    times = df["time"].to_numpy()
    closes = df["close"].to_numpy()
    lows = df["low"].to_numpy()

    n = len(df)
    rounds_out: list[Round] = []
    round_num = 0

    open_round = None          # dict of in-progress round state, or None
    blocked_today = False      # True on the same day a round just closed

    for i in range(n):
        t = pd.Timestamp(times[i])
        close = closes[i]
        low = lows[i]

        if open_round is None:
            if blocked_today:
                blocked_today = False   # one day has now passed
                continue
            round_num += 1
            open_round = {
                "round_num": round_num,
                "open_date": t,
                "open_price": close,
                "units": 1,
                "addon_fired": False,
                "addon_date": None,
                "addon_price": None,
                "avg_entry": close,
                "days_elapsed": 0,
            }
            continue

        open_round["days_elapsed"] += 1
        op = open_round["open_price"]
        avg = open_round["avg_entry"]

        # 1. Addon check (one-shot).
        if not open_round["addon_fired"] and close <= op * (1.0 - ADD_DROP):
            open_round["addon_fired"] = True
            open_round["addon_date"] = t
            open_round["addon_price"] = close
            open_round["units"] = 2
            open_round["avg_entry"] = avg = (op + close) / 2.0

        # 2. Stop check — pinned to the INITIAL entry, never moved by the addon.
        stop_price = op * (1.0 - STOP_LOSS)
        stop_hit = (close <= stop_price) if stop_mode == "close" else (low <= stop_price)
        if stop_hit:
            exit_price = close if stop_mode == "close" else stop_price
            rounds_out.append(_close(open_round, t, exit_price, "stop"))
            open_round = None
            blocked_today = True
            continue

        # 3. Profit check.
        profit_price = avg * (1.0 + EXIT_PROFIT)
        if close >= profit_price:
            rounds_out.append(_close(open_round, t, close, "profit"))
            open_round = None
            blocked_today = True
            continue

        # 4. Force exit at day MAX_DAYS.
        if open_round["days_elapsed"] >= MAX_DAYS:
            rounds_out.append(_close(open_round, t, close, "force"))
            open_round = None
            blocked_today = True
            continue

    # Leave a still-open round out of closed-round metrics (matches the live
    # daemon: an open round contributes nothing to net_pnl until it closes).
    return rounds_out


def _close(rnd: dict, close_date, close_price: float, reason: str) -> Round:
    units = rnd["units"]
    avg_entry = rnd["avg_entry"]
    gross = (close_price / avg_entry) - 1.0
    cost = COST_PER_UNIT * units
    net = gross - cost
    return Round(
        round_num=rnd["round_num"],
        open_date=rnd["open_date"],
        open_price=rnd["open_price"],
        units=units,
        addon_fired=rnd["addon_fired"],
        addon_date=rnd["addon_date"],
        addon_price=rnd["addon_price"],
        avg_entry=avg_entry,
        close_date=close_date,
        close_price=close_price,
        exit_reason=reason,
        days_elapsed=rnd["days_elapsed"],
        gross_pnl=gross,
        net_pnl=net,
    )
