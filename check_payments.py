#!/usr/bin/env python3
"""
check_payments.py — Daily payment check
Run daily at 08:00 UTC (via cron or systemd timer).

Crontab example:
  0 8 * * * cd /opt/cryptobot && python3 check_payments.py >> data/billing.log 2>&1

Actions:
  - Find all users with invoices overdue by > GRACE_PERIOD_DAYS.
  - Mark their accounts as paused in the billing table.
  - Send reminder email / Telegram to the user.
  - Send admin summary.
  - When invoice is paid (via Stripe webhook), bot resumes automatically.
"""

import sys, os, sqlite3, smtplib
from datetime import datetime, timedelta, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.profit_share import (
    get_unpaid_invoices, ensure_billing_table,
    GRACE_PERIOD_DAYS
)
import config


def _log(msg):
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"[{ts}] {msg}", flush=True)


def _send_reminder_email(email: str, username: str, amount: float, days_overdue: int):
    """Send payment reminder email to the user."""
    if not config.EMAIL_USER or not config.EMAIL_PASS:
        return

    subject = f"FlinkTrade — Payment reminder (${amount:.2f} due)"
    body = f"""Hi {username},

Your FlinkTrade profit-share invoice of ${amount:.2f} is {days_overdue} days overdue.

As a reminder, our model is simple:
- You keep 75% of all profits
- We take 25% only when you profit

Please pay at {config.APP_URL}/billing to keep your bot running.

After {GRACE_PERIOD_DAYS} days without payment, your bot will be paused automatically.

FlinkTrade Team
"""
    try:
        msg = MIMEMultipart()
        msg['From']    = config.EMAIL_USER
        msg['To']      = email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        with smtplib.SMTP(config.EMAIL_HOST, config.EMAIL_PORT) as server:
            server.starttls()
            server.login(config.EMAIL_USER, config.EMAIL_PASS)
            server.sendmail(config.EMAIL_USER, email, msg.as_string())
        _log(f"  Reminder email sent to {email}")
    except Exception as e:
        _log(f"  Email error ({email}): {e}")


def run():
    _log("=== Payment check start ===")
    ensure_billing_table()

    unpaid = get_unpaid_invoices()  # all users
    now    = datetime.utcnow()

    paused_users  = []
    warned_users  = []

    db_path = os.path.join(os.path.dirname(__file__), 'data', 'users.db')

    for inv in unpaid:
        if inv['amount_owed'] <= 0:
            continue

        # Days since invoice was created
        try:
            created_dt = datetime.fromisoformat(str(inv['created_at']))
            days_old   = (now - created_dt).days
        except Exception:
            continue

        uid = inv['user_id']

        # Get user info
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        user = conn.execute(
            'SELECT username, email FROM users WHERE id=?', (uid,)
        ).fetchone()
        conn.close()

        if not user:
            continue

        username = user['username']
        email    = user['email']
        amount   = inv['amount_owed']
        period   = f"{inv['period_year']}-{str(inv['period_month']).zfill(2)}"

        if days_old >= GRACE_PERIOD_DAYS:
            # Bot will be paused via is_bot_paused() in bot.py / risk_manager
            paused_users.append({'username': username, 'email': email,
                                  'amount': amount, 'days': days_old, 'period': period})
            _log(f"  PAUSED: {username} ({email}) — ${amount:.2f} for {period}, {days_old} days overdue")
        elif days_old >= GRACE_PERIOD_DAYS // 2:
            # Send warning reminder at 7 days (half of 14-day grace period)
            warned_users.append({'username': username, 'email': email,
                                  'amount': amount, 'days': days_old, 'period': period})
            _log(f"  WARNING: {username} ({email}) — ${amount:.2f} for {period}, {days_old} days old")
            _send_reminder_email(email, username, amount, days_old)

    _log(f"\nResult: {len(paused_users)} bots paused, {len(warned_users)} warnings sent")

    # Admin Telegram summary
    try:
        from app.telegram import send as tg_send
        if config.TELEGRAM_ENABLED and (paused_users or warned_users):
            lines = ["<b>Payment check complete</b>"]
            if paused_users:
                lines.append(f"\nPaused ({len(paused_users)}):")
                for u in paused_users:
                    lines.append(f"  • {u['username']} — ${u['amount']:.2f} ({u['days']}d overdue)")
            if warned_users:
                lines.append(f"\nWarned ({len(warned_users)}):")
                for u in warned_users:
                    lines.append(f"  • {u['username']} — ${u['amount']:.2f} ({u['days']}d old)")
            tg_send('\n'.join(lines))
    except Exception:
        pass

    _log("=== Payment check done ===")


if __name__ == '__main__':
    run()
