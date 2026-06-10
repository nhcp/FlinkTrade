# ─────────────────────────────────────────────────────────────────────────────
#  ib_tracker.py  —  IC Markets IB referral tracking
#
#  Tracks:
#    - Every time a logged-in user clicks the IB referral banner
#    - Click timestamp, user_id, IP, referrer
#
#  Admin can view total clicks, unique users who clicked, and estimated
#  IB commission earnings (based on configured per-lot or flat-fee rate).
#
#  DB table: ib_clicks
# ─────────────────────────────────────────────────────────────────────────────

import sqlite3, os, sys
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH  = os.path.join(BASE_DIR, 'data', 'users.db')

IB_REFERRAL_URL = os.getenv('ICMARKETS_IB_REFERRAL_URL', 'https://icmarkets.com/?camp=30870')
IB_EST_REVENUE_PER_CLICK = float(os.getenv('IB_EST_REVENUE_PER_CLICK', '0'))  # optional estimate


def ensure_ib_table():
    """Create ib_clicks table if it doesn't exist."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS ib_clicks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER,
            ip_address  TEXT,
            referrer    TEXT,
            user_agent  TEXT,
            clicked_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()


def record_click(user_id: int = None, ip_address: str = None,
                 referrer: str = None, user_agent: str = None):
    """Record a single IB banner click."""
    ensure_ib_table()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        'INSERT INTO ib_clicks (user_id, ip_address, referrer, user_agent) VALUES (?,?,?,?)',
        (user_id, ip_address, referrer, user_agent)
    )
    conn.commit()
    conn.close()


def get_click_stats() -> dict:
    """Admin: return aggregated click statistics."""
    ensure_ib_table()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    total_clicks  = conn.execute('SELECT COUNT(*) as n FROM ib_clicks').fetchone()['n']
    unique_users  = conn.execute(
        'SELECT COUNT(DISTINCT user_id) as n FROM ib_clicks WHERE user_id IS NOT NULL'
    ).fetchone()['n']

    # Clicks per day (last 30 days)
    daily = conn.execute('''
        SELECT DATE(clicked_at) as day, COUNT(*) as clicks
        FROM ib_clicks
        WHERE clicked_at >= DATE('now', '-30 days')
        GROUP BY day ORDER BY day DESC
    ''').fetchall()

    # Recent clicks
    recent = conn.execute('''
        SELECT ic.id, ic.user_id, u.username, ic.ip_address, ic.clicked_at
        FROM ib_clicks ic
        LEFT JOIN users u ON ic.user_id = u.id
        ORDER BY ic.clicked_at DESC
        LIMIT 50
    ''').fetchall()

    conn.close()

    return {
        'total_clicks':          total_clicks,
        'unique_users':          unique_users,
        'referral_url':          IB_REFERRAL_URL,
        'est_revenue_per_click': IB_EST_REVENUE_PER_CLICK,
        'est_total_revenue':     round(total_clicks * IB_EST_REVENUE_PER_CLICK, 2),
        'daily':  [{'day': r['day'], 'clicks': r['clicks']} for r in daily],
        'recent': [{'id': r['id'], 'user_id': r['user_id'],
                    'username': r['username'] or 'Guest',
                    'ip': r['ip_address'] or '—',
                    'clicked_at': r['clicked_at']} for r in recent],
    }


def get_user_click_count(user_id: int) -> int:
    """Return how many times a specific user has clicked the IB banner."""
    ensure_ib_table()
    conn = sqlite3.connect(DB_PATH)
    n = conn.execute('SELECT COUNT(*) FROM ib_clicks WHERE user_id=?', (user_id,)).fetchone()[0]
    conn.close()
    return n
