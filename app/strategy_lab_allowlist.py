"""Email allowlist gate for /strategy-lab and everything under it.

Strategy Lab exposes internal trading-strategy performance data (the 58
paper strategies' live P&L, plus the separate MEXC/WEEX live-research
systems) that isn't meant for every signed-up account. Signup is open and
only requires email verification — no admin/domain restriction — so
without this gate any account that signs up can reach it.

ALLOWED_EMAILS is the single source of truth for who can reach strategy-lab
routes once logged in. It does NOT affect signup or login — an account not
on this list still exists and can use the rest of the app normally, it just
can't reach /strategy-lab or any /api/strategy-lab/* route.

To grant/revoke access: edit ALLOWED_EMAILS below and restart
flinktrade.service (see CLAUDE.md's restart instructions — Flask keeps old
code in memory until restarted). Emails are matched case-insensitively.
"""

ALLOWED_EMAILS = {
    'nhcp@live.com',
}


def is_allowed(email: str) -> bool:
    return bool(email) and email.strip().lower() in ALLOWED_EMAILS
