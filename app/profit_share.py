# ─────────────────────────────────────────────────────────────────────────────
#  profit_share.py  —  FlinkTrade monetization engine
#
#  Model: FREE for everyone. 50% of net monthly profit above high watermark.
#
#  High watermark logic:
#    - HWM starts at STARTING_BALANCE ($10,000).
#    - At month-end, net_profit = balance - HWM.
#    - If net_profit > 0: invoice = net_profit × 50%; HWM updates to current balance.
#    - If net_profit <= 0: invoice = $0; HWM stays put (loss carry-forward).
#    - Platform never collects on recovered losses, only on new all-time highs.
#
#  DB table: billing (see ensure_billing_table())
#  Bot pause: is_bot_paused() returns True if any invoice > 14 days unpaid.
# ─────────────────────────────────────────────────────────────────────────────

import sqlite3, os, sys
from datetime import datetime, timedelta, timezone

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH  = os.path.join(BASE_DIR, 'data', 'users.db')

PROFIT_SHARE_PCT    = float(os.getenv('PROFIT_SHARE_PCT', '0.5'))
GRACE_PERIOD_DAYS   = int(os.getenv('PAYMENT_GRACE_DAYS', '14'))
MIN_INVOICE_AMOUNT  = 1.00  # don't invoice under $1


def ensure_billing_table():
    """Create billing table if it doesn't exist. Safe to call multiple times."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS billing (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id             INTEGER NOT NULL,
            period_year         INTEGER NOT NULL,
            period_month        INTEGER NOT NULL,
            gross_profit        REAL    NOT NULL DEFAULT 0.0,
            high_watermark      REAL    NOT NULL,
            net_above_hwm       REAL    NOT NULL DEFAULT 0.0,
            share_pct           REAL    NOT NULL DEFAULT 0.5,
            amount_owed         REAL    NOT NULL DEFAULT 0.0,
            amount_paid         REAL    NOT NULL DEFAULT 0.0,
            status              TEXT    NOT NULL DEFAULT 'pending',
            stripe_invoice_id   TEXT,
            stripe_payment_id   TEXT,
            due_date            TIMESTAMP,
            paid_at             TIMESTAMP,
            created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, period_year, period_month)
        )
    ''')
    conn.commit()
    conn.close()


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_current_high_watermark(user_id: int) -> float:
    """
    Return the user's current high watermark (the balance level above which
    new profit share is owed). Starts at STARTING_BALANCE if no billing history.
    """
    ensure_billing_table()
    conn = _conn()
    # HWM = the balance at the end of the last period where profit was positive
    # = starting balance + all net_above_hwm amounts that were invoiced
    row = conn.execute(
        '''SELECT SUM(net_above_hwm) as total_profit
           FROM billing
           WHERE user_id = ? AND status IN ('paid', 'pending', 'invoiced')''',
        (user_id,)
    ).fetchone()
    conn.close()
    total = float(row['total_profit'] or 0)
    return round(config.STARTING_BALANCE + total, 2)


def get_monthly_profit(user_id: int, year: int, month: int) -> float:
    """Sum of realised P&L (dollar-weighted, net of fees/slippage) for this
    user's REAL closed trades in the given calendar month — from
    user_real_trades, the same ledger /live-portfolio reads, not the paper
    simulation state."""
    from app.live_execution import get_user_realized_pnl
    since = f'{year:04d}-{month:02d}-01T00:00:00Z'
    if month == 12:
        until = f'{year + 1:04d}-01-01T00:00:00Z'
    else:
        until = f'{year:04d}-{month + 1:02d}-01T00:00:00Z'
    return get_user_realized_pnl(user_id, since=since, until=until)


def get_real_balance(user_id: int) -> float:
    """Notional account balance used for HWM comparisons: a fixed baseline
    (config.STARTING_BALANCE) plus this user's all-time realized REAL P&L.
    Replaces the old paper-simulation state.json balance, which started at
    a fake $1,000 and never moved."""
    from app.live_execution import get_user_realized_pnl
    return round(config.STARTING_BALANCE + get_user_realized_pnl(user_id), 2)


def get_user_share_pct(user_id: int) -> float:
    """Effective profit-share rate for this user: an admin-set per-user
    override (users.profit_share_pct) if one has been set, else the
    platform default (PROFIT_SHARE_PCT). The DB column defaults to 0.0 and
    no admin flow currently offers 0% as a deliberate choice, so a stored
    0 is treated as 'no override' rather than 'comp this user to 0%'."""
    conn = _conn()
    row = conn.execute('SELECT profit_share_pct FROM users WHERE id=?', (user_id,)).fetchone()
    conn.close()
    pct = float(row['profit_share_pct']) if row and row['profit_share_pct'] else 0.0
    return pct if pct > 0 else PROFIT_SHARE_PCT


def calculate_monthly_invoice(user_id: int, year: int, month: int) -> dict:
    """
    Calculate how much the user owes for the given month.
    Returns a dict with all values needed to create the invoice record.
    """
    ensure_billing_table()

    # Check if already processed
    conn = _conn()
    existing = conn.execute(
        'SELECT * FROM billing WHERE user_id=? AND period_year=? AND period_month=?',
        (user_id, year, month)
    ).fetchone()
    conn.close()
    if existing:
        return dict(existing)

    hwm          = get_current_high_watermark(user_id)
    gross_profit = get_monthly_profit(user_id, year, month)

    # Net profit above HWM, computed off the REAL trading ledger
    current_balance = get_real_balance(user_id)
    net_above = max(0.0, current_balance - hwm)

    share_pct   = get_user_share_pct(user_id)
    amount_owed = round(net_above * share_pct, 2) if net_above > 0 else 0.0

    status   = 'zero' if amount_owed < MIN_INVOICE_AMOUNT else 'pending'
    due_date = (datetime.utcnow() + timedelta(days=GRACE_PERIOD_DAYS)).isoformat()

    return {
        'user_id':       user_id,
        'period_year':   year,
        'period_month':  month,
        'gross_profit':  gross_profit,
        'high_watermark': hwm,
        'net_above_hwm': round(net_above, 2),
        'share_pct':     share_pct,
        'amount_owed':   amount_owed,
        'amount_paid':   0.0,
        'status':        status,
        'due_date':      due_date,
    }


def record_invoice(user_id: int, year: int, month: int,
                   stripe_invoice_id: str = None) -> dict:
    """
    Calculate and persist the monthly invoice. Safe to call multiple times —
    will not create a duplicate (UNIQUE constraint on user_id + period).
    Returns the invoice dict.
    """
    inv = calculate_monthly_invoice(user_id, year, month)
    ensure_billing_table()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        '''INSERT OR IGNORE INTO billing
           (user_id, period_year, period_month, gross_profit, high_watermark,
            net_above_hwm, share_pct, amount_owed, status, stripe_invoice_id, due_date)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
        (user_id, year, month,
         inv['gross_profit'], inv['high_watermark'], inv['net_above_hwm'],
         inv['share_pct'], inv['amount_owed'], inv['status'],
         stripe_invoice_id, inv.get('due_date'))
    )
    conn.commit()
    conn.close()
    return inv


def mark_paid(invoice_id: int, stripe_payment_id: str = None,
              amount: float = None) -> bool:
    """Mark an invoice as paid. Called by Stripe webhook or admin."""
    ensure_billing_table()
    conn = sqlite3.connect(DB_PATH)
    row  = conn.execute('SELECT amount_owed FROM billing WHERE id=?',
                        (invoice_id,)).fetchone()
    if not row:
        conn.close()
        return False
    paid = amount if amount is not None else float(row[0])
    conn.execute(
        '''UPDATE billing
           SET status='paid', amount_paid=?, stripe_payment_id=?, paid_at=?
           WHERE id=?''',
        (paid, stripe_payment_id, datetime.utcnow().isoformat(), invoice_id)
    )
    conn.commit()
    conn.close()
    return True


def get_invoices(user_id: int, limit: int = 24) -> list:
    """Return invoice history for a user, newest first."""
    ensure_billing_table()
    conn = _conn()
    rows = conn.execute(
        '''SELECT * FROM billing WHERE user_id=?
           ORDER BY period_year DESC, period_month DESC LIMIT ?''',
        (user_id, limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_unpaid_invoices(user_id: int = None) -> list:
    """
    Return all pending invoices with a positive amount_owed.
    If user_id is given, filter to that user only.
    """
    ensure_billing_table()
    conn = _conn()
    if user_id:
        rows = conn.execute(
            "SELECT * FROM billing WHERE user_id=? AND status='pending' AND amount_owed > 0",
            (user_id,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM billing WHERE status='pending' AND amount_owed > 0"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def is_bot_paused(user_id: int) -> bool:
    """
    Return True if the user has an unpaid invoice older than GRACE_PERIOD_DAYS.
    The trading bot checks this before opening new positions.
    """
    unpaid = get_unpaid_invoices(user_id)
    cutoff = datetime.utcnow() - timedelta(days=GRACE_PERIOD_DAYS)
    for inv in unpaid:
        if inv['amount_owed'] <= 0:
            continue
        try:
            created = datetime.fromisoformat(str(inv['created_at']))
            if created < cutoff:
                return True
        except Exception:
            pass
    return False


def create_stripe_invoice(user_id: int, invoice_id: int, amount: float,
                          period_label: str) -> dict:
    """
    Create a Stripe invoice (one-time, not subscription) for the given amount.
    Returns {"stripe_invoice_id": str} or {"error": str}.
    """
    stripe_key = os.getenv('STRIPE_SECRET_KEY', '')
    if not stripe_key:
        return {'error': 'Stripe not configured'}

    # Get user email
    conn = _conn()
    row  = conn.execute('SELECT email FROM users WHERE id=?', (user_id,)).fetchone()
    conn.close()
    if not row:
        return {'error': 'User not found'}

    try:
        import stripe
        stripe.api_key = stripe_key

        # Find or create Stripe customer
        customers = stripe.Customer.list(email=row['email'], limit=1)
        if customers.data:
            customer_id = customers.data[0].id
        else:
            cust = stripe.Customer.create(email=row['email'],
                                          metadata={'cryptobot_user_id': str(user_id)})
            customer_id = cust.id

        # Create invoice item
        share_pct = get_user_share_pct(user_id)
        stripe.InvoiceItem.create(
            customer=customer_id,
            amount=int(amount * 100),  # cents
            currency='usd',
            description=f'FlinkTrade — profit share {period_label} '
                        f'({share_pct*100:.0f}% of ${amount/share_pct:.2f} net profit)',
        )

        # Create and finalize invoice
        inv = stripe.Invoice.create(
            customer=customer_id,
            collection_method='send_invoice',
            days_until_due=GRACE_PERIOD_DAYS,
            metadata={'cryptobot_invoice_id': str(invoice_id), 'user_id': str(user_id)},
        )
        stripe.Invoice.finalize_invoice(inv.id)
        stripe.Invoice.send_invoice(inv.id)

        # Update billing record with Stripe invoice ID
        db = sqlite3.connect(DB_PATH)
        db.execute("UPDATE billing SET stripe_invoice_id=?, status='invoiced' WHERE id=?",
                   (inv.id, invoice_id))
        db.commit()
        db.close()

        return {'stripe_invoice_id': inv.id, 'invoice_url': inv.hosted_invoice_url}

    except ImportError:
        return {'error': 'stripe package not installed — run: pip install stripe'}
    except Exception as e:
        return {'error': str(e)}


def handle_stripe_webhook(payload: bytes, sig_header: str) -> dict:
    """Process Stripe webhook — called from /api/stripe/webhook route."""
    stripe_key     = os.getenv('STRIPE_SECRET_KEY', '')
    webhook_secret = os.getenv('STRIPE_WEBHOOK_SECRET', '')
    if not stripe_key:
        return {'error': 'Stripe not configured'}

    try:
        import stripe
        stripe.api_key = stripe_key
        event = stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
    except Exception as e:
        return {'error': str(e)}

    if event['type'] == 'invoice.paid':
        obj     = event['data']['object']
        meta    = obj.get('metadata', {})
        inv_id  = meta.get('cryptobot_invoice_id')
        if inv_id:
            mark_paid(int(inv_id),
                      stripe_payment_id=obj.get('payment_intent'),
                      amount=obj.get('amount_paid', 0) / 100)

    return {'status': 'ok'}


def get_profit_share_status(user_id: int) -> dict:
    """Full profit-share dashboard snapshot for a user."""
    ensure_billing_table()
    hwm        = get_current_high_watermark(user_id)
    unpaid     = get_unpaid_invoices(user_id)
    invoices   = get_invoices(user_id, limit=12)
    paused     = is_bot_paused(user_id)
    total_paid = sum(i['amount_paid'] for i in invoices if i['status'] == 'paid')
    total_owed = sum(i['amount_owed'] for i in unpaid)

    balance    = get_real_balance(user_id)
    share_pct  = get_user_share_pct(user_id)

    return {
        'model':           'profit_share',
        'share_pct':       share_pct,
        'high_watermark':  hwm,
        'current_balance': balance,
        'unrealised_gain': round(max(0.0, balance - hwm), 2),
        'projected_fee':   round(max(0.0, balance - hwm) * share_pct, 2),
        'total_paid':      round(total_paid, 2),
        'total_owed':      round(total_owed, 2),
        'unpaid_invoices': len(unpaid),
        'bot_paused':      paused,
        'grace_days':      GRACE_PERIOD_DAYS,
        'invoices':        invoices,
    }


def get_all_users_summary() -> list:
    """Admin: return profit-share summary for all active users."""
    ensure_billing_table()
    conn  = _conn()
    users = conn.execute(
        'SELECT id, username, email FROM users WHERE email_verified=1'
    ).fetchall()
    conn.close()

    result = []
    for u in users:
        status = get_profit_share_status(u['id'])
        result.append({
            'user_id':   u['id'],
            'username':  u['username'],
            'email':     u['email'],
            **{k: status[k] for k in
               ('high_watermark', 'current_balance', 'unrealised_gain',
                'projected_fee', 'total_paid', 'total_owed', 'bot_paused')},
        })
    return result
