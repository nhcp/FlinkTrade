# ─────────────────────────────────────────────────────────────────────────────
#  billing.py  —  Compatibility shim (admin plan management only)
#
#  Monetization model: see app/profit_share.py
#  Everyone is on the FREE plan with live trading enabled.
#  50% profit-share is collected monthly via billing_cron.py.
#
#  This file retains admin plan overrides (set_user_plan) used by /admin,
#  and the checkout stub for any future feature gating.
# ─────────────────────────────────────────────────────────────────────────────

import sqlite3, os, sys
from datetime import datetime, timedelta, timezone

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH  = os.path.join(BASE_DIR, 'data', 'users.db')

# All users are on the free plan — profit-share handled separately
PLANS = {
    'free': {'label': 'Free (Profit-Share)', 'price_month': 0, 'live_trading': True},
}


def get_user_plan(user_id: int) -> dict:
    """Return plan info. Everyone can trade; profit-share is collected monthly."""
    from app.profit_share import get_user_share_pct
    return {
        'plan':             'free',
        'active':           True,
        'live_trading':     True,
        'profit_share_pct': get_user_share_pct(user_id),
        'model':            'profit_share',
    }


def can_use_live_trading(user_id: int) -> bool:
    return True


def set_user_plan(user_id: int, plan: str, months: int = None,
                  profit_share_pct: float = 0.25) -> bool:
    """Admin override — stored in DB but has no effect on live trading access."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        'UPDATE users SET plan=?, profit_share_pct=? WHERE id=?',
        (plan, profit_share_pct, user_id)
    )
    conn.commit()
    conn.close()
    return True


def create_checkout_session(user_id: int, plan: str, success_url: str,
                            cancel_url: str) -> dict:
    """Stub — no subscription checkout. Profit-share is invoiced monthly."""
    return {'error': 'No subscription required — see /billing for profit-share details'}


def calculate_profit_share(user_id: int, gross_pnl: float) -> float:
    """Calculate platform share, honoring any admin-set per-user override.
    Delegates to profit_share module."""
    from app.profit_share import get_user_share_pct
    if gross_pnl <= 0:
        return 0.0
    return round(gross_pnl * get_user_share_pct(user_id), 2)
