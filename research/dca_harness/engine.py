"""
DCA basket lot-mode backtest engine.

Simulates the live S5 DCA Bot mechanic (app/strategy_lab.py:_run_dca_tick,
$500/4h, basket-average +2%/-1.5% exit, $150 skip-entry safety gate, $200
global drawdown_protection circuit breaker) at 5m resolution over cached
Binance BTCUSDT history, with pluggable hooks so every swept variant family
is just a config, not new code.

Research/paper only. Never touches app/, data/strategy_lab/, or any live
service. Pre-registered manifest: docs/research-pipeline.md.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd

TAKER_COST_PER_SIDE = 0.00145  # 0.145%/side, 0.29% round-trip (matches CLAUDE.md fee structure)
BASE_LOT_USD = 500.0           # confirmed live value (DCA_FIXED_AMOUNT), not the stale $100 desc string
ENTRY_INTERVAL_H = 4
PROFIT_TARGET = 0.02
BASE_LOSS_LIMIT = 0.015
ENTRY_SKIP_UNREALIZED_USD = -150.0
GLOBAL_DRAWDOWN_USD = -200.0


@dataclass
class VariantConfig:
    name: str
    family: str = ""
    # F1 — basket-growth cap
    max_lots: int | None = None
    max_notional_usd: float | None = None
    # F2 — mid-basket entry-drift gate
    drift_gate_pct: float | None = None       # skip next buy if (price/basket_first_entry - 1) < this
    # F3 — ATR-scaled loss limit
    atr_loss_mult: float | None = None        # loss_limit = clamp(0.01, 0.03, mult * atr14_1h_pct/100)
    # F4 — time-based basket exit / D2 weekly variant
    time_exit_hours: float | None = None
    weekly_force_exit: bool = False           # D2: force-close every Sunday 00:00 UTC, no % loss trigger
    disable_loss_limit: bool = False          # D2 companion: remove the -1.5% trigger
    # F5 — taper / vol-scaled sizing
    taper_decay: float | None = None          # amount_n = 500 * decay^max(0, n-6)
    vol_scale: bool = False                   # amount = 500 * clamp(0.5,1.5, atr_target/current_atr)
    # F6 — faster trend entry gate (EMA fast/slow on 1H)
    ema_fast: int | None = None
    ema_slow: int | None = None
    # F7 — cooldown after a loss basket
    cooldown_slots: int | None = None
    # baseline toggles (all True = faithful live replica, i.e. D5)
    use_ema200_filter: bool = True
    use_rsi_multiplier: bool = True
    use_entry_skip_gate: bool = True
    use_global_drawdown: bool = True


@dataclass
class Lot:
    entry_time: pd.Timestamp
    entry_price: float
    qty: float
    cost_usd: float


@dataclass
class Basket:
    lots: list = field(default_factory=list)

    @property
    def n_lots(self):
        return len(self.lots)

    @property
    def total_invested(self):
        return sum(l.cost_usd for l in self.lots)

    @property
    def total_qty(self):
        return sum(l.qty for l in self.lots)

    @property
    def first_entry_time(self):
        return self.lots[0].entry_time

    @property
    def first_entry_price(self):
        return self.lots[0].entry_price

    def unrealized(self, price):
        return sum((price - l.entry_price) * l.qty for l in self.lots)


def simulate(df: pd.DataFrame, cfg: VariantConfig) -> dict:
    """
    df must be 5m-resolution with point-in-time-correct columns already
    computed (see indicators.py): close, ema200_1h, ema9_1h, ema21_1h,
    rsi_1d, atr14_1h_pct.
    Returns dict with 'baskets' (list of closed-basket records) and
    'trades' (per-lot records) for downstream gate metrics.
    """
    fast_col = f"ema{cfg.ema_fast}_1h" if cfg.ema_fast else None
    slow_col = f"ema{cfg.ema_slow}_1h" if cfg.ema_slow else None

    times = df["time"].to_numpy()
    prices = df["close"].to_numpy()
    ema200 = df["ema200_1h"].to_numpy()
    rsi1d = df["rsi_1d"].to_numpy()
    atr_pct = df["atr14_1h_pct"].to_numpy()
    fast = df[fast_col].to_numpy() if fast_col else None
    slow = df[slow_col].to_numpy() if slow_col else None

    n = len(df)
    basket = None
    last_entry_ts = None
    blocked_until_date = None
    cooldown_remaining = 0
    baskets_out = []
    atr_target = np.nanmedian(atr_pct)

    for i in range(n):
        t = pd.Timestamp(times[i])
        price = prices[i]
        if not np.isfinite(price):
            continue

        # ── global drawdown_protection: checked every tick, dollar-based, all strategies ──
        if cfg.use_global_drawdown and basket is not None:
            unreal = basket.unrealized(price)
            if unreal < GLOBAL_DRAWDOWN_USD:
                baskets_out.append(_close(basket, t, price, "drawdown_protection"))
                basket = None
                blocked_until_date = (t + timedelta(days=1)).normalize()
                last_entry_ts = None
                continue

        if blocked_until_date is not None and t >= blocked_until_date:
            blocked_until_date = None

        # ── exit check (basket-average %) ──────────────────────────────────
        if basket is not None:
            unreal = basket.unrealized(price)
            invested = basket.total_invested
            pnl_pct = unreal / invested if invested > 0 else 0.0

            loss_limit = BASE_LOSS_LIMIT
            if cfg.atr_loss_mult is not None:
                a = atr_pct[i]
                if np.isfinite(a):
                    loss_limit = min(0.03, max(0.01, cfg.atr_loss_mult * a / 100.0))

            hit_time_exit = False
            if cfg.time_exit_hours is not None:
                age_h = (t - basket.first_entry_time).total_seconds() / 3600.0
                hit_time_exit = age_h >= cfg.time_exit_hours
            if cfg.weekly_force_exit:
                hit_time_exit = hit_time_exit or (t.weekday() == 6 and t.hour == 0 and t.minute == 0)

            exit_reason = None
            if pnl_pct >= PROFIT_TARGET:
                exit_reason = "dca_profit_target"
            elif (not cfg.disable_loss_limit) and pnl_pct <= -loss_limit:
                exit_reason = "dca_loss_limit"
            elif hit_time_exit:
                exit_reason = "time_exit"

            if exit_reason:
                baskets_out.append(_close(basket, t, price, exit_reason))
                if exit_reason in ("dca_loss_limit", "drawdown_protection") and cfg.cooldown_slots:
                    cooldown_remaining = cfg.cooldown_slots
                basket = None
                last_entry_ts = None
                continue

        # ── entry check ───────────────────────────────────────────────────
        if blocked_until_date is not None:
            continue

        should_buy = last_entry_ts is None or (t - last_entry_ts).total_seconds() / 3600.0 >= ENTRY_INTERVAL_H
        if not should_buy:
            continue

        if cooldown_remaining > 0:
            cooldown_remaining -= 1
            last_entry_ts = t  # consume the slot so cadence stays on-schedule
            continue

        # NOTE: gated skips below deliberately do NOT touch last_entry_ts.
        # app/strategy_lab.py:1252 only sets last_dca_time inside the actual
        # buy block — a gated tick leaves it untouched, so the live bot
        # retries on the very next tick once eligible, not after another
        # full 4h. Setting last_entry_ts here would silently starve entry
        # frequency during any gated period (this was a real bug, caught by
        # validate.py: it undercounted simulated baskets 22 vs 28 real).
        if cfg.use_entry_skip_gate and basket is not None:
            if basket.unrealized(price) < ENTRY_SKIP_UNREALIZED_USD:
                continue

        if cfg.use_ema200_filter:
            e200 = ema200[i]
            if np.isfinite(e200) and price < e200:
                continue

        if fast is not None and slow is not None:
            f, s = fast[i], slow[i]
            if np.isfinite(f) and np.isfinite(s) and f < s:
                continue

        if cfg.max_lots is not None and basket is not None and basket.n_lots >= cfg.max_lots:
            baskets_out.append(_close(basket, t, price, "cap_force_exit"))
            basket = None

        if cfg.max_notional_usd is not None and basket is not None and \
           basket.total_invested >= cfg.max_notional_usd:
            baskets_out.append(_close(basket, t, price, "cap_force_exit"))
            basket = None

        if cfg.drift_gate_pct is not None and basket is not None:
            drift = (price - basket.first_entry_price) / basket.first_entry_price
            if drift < cfg.drift_gate_pct:
                continue

        buy_mult = 1.0
        if cfg.use_rsi_multiplier:
            r = rsi1d[i]
            if np.isfinite(r):
                buy_mult = 1.5 if r < 35 else (0.5 if r > 65 else 1.0)
            buy_mult = min(2.0, max(0.25, buy_mult))

        amount = BASE_LOT_USD * buy_mult
        if cfg.taper_decay is not None and basket is not None:
            n_lots = basket.n_lots
            amount *= cfg.taper_decay ** max(0, n_lots - 6)
            amount = max(100.0, amount)
        if cfg.vol_scale:
            a = atr_pct[i]
            if np.isfinite(a) and a > 0:
                amount *= min(1.5, max(0.5, atr_target / a))

        qty = amount / price
        if basket is None:
            basket = Basket()
        basket.lots.append(Lot(entry_time=t, entry_price=price, qty=qty, cost_usd=amount))
        last_entry_ts = t

    if basket is not None and basket.n_lots > 0:
        baskets_out.append(_close(basket, pd.Timestamp(times[-1]), prices[-1], "eod_open"))

    return {"baskets": baskets_out}


def _close(basket: Basket, exit_time, exit_price, reason) -> dict:
    gross = sum((exit_price - l.entry_price) * l.qty for l in basket.lots)
    invested = basket.total_invested
    fee_in = sum(l.cost_usd * TAKER_COST_PER_SIDE for l in basket.lots)
    fee_out = sum((exit_price * l.qty) * TAKER_COST_PER_SIDE for l in basket.lots)
    net = gross - fee_in - fee_out
    return {
        "n_lots": basket.n_lots,
        "first_entry_time": basket.first_entry_time,
        "last_entry_time": basket.lots[-1].entry_time,
        "exit_time": exit_time,
        "exit_price": exit_price,
        "invested": invested,
        "gross_pnl": gross,
        "fees": fee_in + fee_out,
        "net_pnl": net,
        "exit_reason": reason,
        "duration_h": (exit_time - basket.first_entry_time).total_seconds() / 3600.0,
    }
