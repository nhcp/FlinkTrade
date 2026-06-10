# ─────────────────────────────────────────────────────────────────────────────
#  risk_manager.py  —  Pre-trade risk gate
#
#  can_trade()       → {"allowed": bool, "reason": str}
#  get_risk_status() → full dashboard data (balances, limits, drawdown)
#
#  Limits (all configurable via .env):
#    MAX_DAILY_LOSS      3%  of starting balance per UTC day
#    MAX_WEEKLY_LOSS     8%  of starting balance per Mon–Sun UTC week
#    MAX_OPEN_POSITIONS  3   concurrent open trades
# ─────────────────────────────────────────────────────────────────────────────

import os
import sys
from datetime import datetime, timezone, timedelta

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config


def _load():
    from app.trader import _load_state
    return _load_state()


def _parse_exit_time(trade: dict):
    raw = trade.get('exit_time') or trade.get('entry_time', '')
    try:
        dt = datetime.fromisoformat(raw)
        return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
    except Exception:
        return None


def _today_utc():
    return datetime.now(timezone.utc).date()


def _week_start_utc():
    today = _today_utc()
    return today - timedelta(days=today.weekday())   # Monday


def get_daily_pnl(user_id=None) -> float:
    """Sum of realised P&L for trades closed today (UTC)."""
    from app.trader import _load_state
    today = _today_utc()
    total = 0.0
    for t in _load_state(user_id)['trades']:
        dt = _parse_exit_time(t)
        if dt and dt.date() == today:
            total += t.get('pnl', 0)
    return round(total, 2)


def get_weekly_pnl(user_id=None) -> float:
    """Sum of realised P&L for trades closed this Mon–Sun week (UTC)."""
    from app.trader import _load_state
    week_start = _week_start_utc()
    total = 0.0
    for t in _load_state(user_id)['trades']:
        dt = _parse_exit_time(t)
        if dt and dt.date() >= week_start:
            total += t.get('pnl', 0)
    return round(total, 2)


def can_trade(user_id=None) -> dict:
    """
    Gate function — call this before opening any new position.
    Returns {"allowed": True/False, "reason": str}.
    """
    from app.trader import _load_state
    state = _load_state(user_id)

    # ── Max concurrent positions ──────────────────
    n_open  = len(state.get('positions', {}))
    max_pos = config.MAX_OPEN_POSITIONS
    if n_open >= max_pos:
        return {"allowed": False,
                "reason": f"Max {max_pos} concurrent positions reached ({n_open} open)"}

    # ── Daily loss limit ──────────────────────────
    daily_pnl   = get_daily_pnl(user_id)
    daily_limit = -(config.MAX_DAILY_LOSS * config.STARTING_BALANCE)
    if daily_pnl <= daily_limit:
        return {"allowed": False,
                "reason": f"Daily loss limit hit: ${daily_pnl:.2f} (limit ${daily_limit:.2f})"}

    # ── Weekly loss limit ─────────────────────────
    weekly_pnl   = get_weekly_pnl(user_id)
    weekly_limit = -(config.MAX_WEEKLY_LOSS * config.STARTING_BALANCE)
    if weekly_pnl <= weekly_limit:
        return {"allowed": False,
                "reason": f"Weekly loss limit hit: ${weekly_pnl:.2f} (limit ${weekly_limit:.2f})"}

    return {"allowed": True, "reason": "All risk checks passed"}


def get_risk_status(user_id=None) -> dict:
    """Full risk snapshot for the dashboard."""
    from app.trader import _load_state
    state = _load_state(user_id)

    balance   = state['balance']
    peak      = state.get('peak_balance', balance)
    n_open    = len(state.get('positions', {}))

    daily_pnl    = get_daily_pnl(user_id)
    weekly_pnl   = get_weekly_pnl(user_id)
    daily_limit  = -(config.MAX_DAILY_LOSS  * config.STARTING_BALANCE)
    weekly_limit = -(config.MAX_WEEKLY_LOSS * config.STARTING_BALANCE)

    # % of limit consumed (0 = none used, 100 = limit exactly hit)
    def _used_pct(pnl, limit):
        if limit == 0:
            return 0.0
        return round(min(pnl / limit * 100, 100), 1)

    check = can_trade(user_id)

    return {
        "allowed":         check["allowed"],
        "block_reason":    check["reason"] if not check["allowed"] else None,
        # daily
        "daily_pnl":       daily_pnl,
        "daily_limit":     round(daily_limit, 2),
        "daily_used_pct":  _used_pct(daily_pnl, daily_limit),
        # weekly
        "weekly_pnl":      weekly_pnl,
        "weekly_limit":    round(weekly_limit, 2),
        "weekly_used_pct": _used_pct(weekly_pnl, weekly_limit),
        # positions
        "open_positions":  n_open,
        "max_positions":   config.MAX_OPEN_POSITIONS,
        # balance
        "balance":         round(balance, 2),
        "peak_balance":    round(peak, 2),
        "drawdown_pct":    round((1 - balance / peak) * 100, 2) if peak else 0.0,
    }
