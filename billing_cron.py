#!/usr/bin/env python3
"""
billing_cron.py — Monthly profit-share invoicing
Run on the 1st of each month (via cron or systemd timer).

Crontab example:
  0 1 1 * * cd /opt/cryptobot && python3 billing_cron.py >> data/billing.log 2>&1

For each active user:
  1. Calculate previous month's net profit above high watermark.
  2. If profit > $1: create billing record and send Stripe invoice.
  3. If profit <= $1: record as 'zero' (no invoice needed).
  4. Send email summary to admin.
"""

import sys, os
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.profit_share import (
    record_invoice, create_stripe_invoice, get_all_users_summary,
    ensure_billing_table, MIN_INVOICE_AMOUNT
)
from app.email import send_profit_share_invoice
import config


def _prev_month():
    now = datetime.now(timezone.utc)
    if now.month == 1:
        return now.year - 1, 12
    return now.year, now.month - 1


def _log(msg):
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"[{ts}] {msg}", flush=True)


def run():
    year, month = _prev_month()
    period_label = datetime(year, month, 1).strftime('%B %Y')
    _log(f"=== Billing cron start — period: {period_label} ===")

    ensure_billing_table()

    # Get all verified users
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'users.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    users = conn.execute(
        'SELECT id, username, email FROM users WHERE email_verified=1'
    ).fetchall()
    conn.close()

    invoiced_count = 0
    zero_count     = 0
    total_owed     = 0.0

    for u in users:
        uid = u['id']
        inv = record_invoice(uid, year, month)

        if inv['status'] == 'zero' or inv['amount_owed'] < MIN_INVOICE_AMOUNT:
            _log(f"  {u['username']} ({u['email']}): $0 profit above HWM — no invoice")
            zero_count += 1
            continue

        amount = inv['amount_owed']
        total_owed += amount
        _log(f"  {u['username']} ({u['email']}): net ${inv['net_above_hwm']:.2f} above HWM → "
             f"invoice ${amount:.2f} (50%)")

        # Create Stripe invoice if configured
        stripe_key = os.getenv('STRIPE_SECRET_KEY', '')
        if stripe_key and 'your_key' not in stripe_key:
            # We need the billing record ID — fetch it
            db = sqlite3.connect(db_path)
            row = db.execute(
                'SELECT id FROM billing WHERE user_id=? AND period_year=? AND period_month=?',
                (uid, year, month)
            ).fetchone()
            db.close()
            if row:
                result = create_stripe_invoice(uid, row[0], amount, period_label)
                if 'error' in result:
                    _log(f"    Stripe error: {result['error']}")
                else:
                    _log(f"    Stripe invoice created: {result.get('stripe_invoice_id')}")

        # Send invoice email via Resend
        try:
            send_profit_share_invoice(
                to=u['email'],
                amount=amount,
                month=period_label,
                breakdown=inv,
            )
        except Exception as e:
            _log(f"    Email error: {e}")

        invoiced_count += 1

    _log(f"\nSummary: {invoiced_count} invoices (${total_owed:.2f} total), "
         f"{zero_count} zero-profit users")
    _log("=== Billing cron done ===")

    # Admin Telegram alert
    try:
        from app.telegram import send as tg_send
        if config.TELEGRAM_ENABLED:
            msg = (f"<b>Monthly billing complete</b> — {period_label}\n"
                   f"Invoiced: {invoiced_count} users / ${total_owed:.2f} total\n"
                   f"Zero-profit: {zero_count} users")
            tg_send(msg)
    except Exception:
        pass


if __name__ == '__main__':
    run()
