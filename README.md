# FlinkTrade — AI-Powered Bitcoin Trading Bot

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)
![Flask](https://img.shields.io/badge/Flask-3.0-black?logo=flask)
![XGBoost](https://img.shields.io/badge/ML-XGBoost-orange)
![Nginx](https://img.shields.io/badge/Nginx-reverse_proxy-green?logo=nginx)
![License](https://img.shields.io/badge/License-Private-red)

Full-stack automated trading platform built with Python and Flask. Trades BTC/USD perpetual futures on Kraken Futures 24/7 using a proprietary dual-version AI signal engine. Monetised via a 25% profit-share model — no subscription, no flat fee.

Live at **[flinktrade.com](https://flinktrade.com)**

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Flask 3.0, Gunicorn |
| Database | SQLite (per-user, encrypted API keys at rest) |
| ML Engine | XGBoost, scikit-learn, pandas, numpy |
| Exchange | Kraken Futures REST + WebSocket API |
| Billing | Stripe (invoicing, webhooks, payment verification) |
| Alerts | Telegram Bot API |
| Auth | TOTP 2FA (pyotp), Fernet AES-256, Flask-Limiter |
| Reverse Proxy | Nginx |
| TLS | Let's Encrypt (Certbot), Cloudflare (CDN + DDoS) |
| Process Manager | systemd |
| Infrastructure | Hetzner Cloud CX22, Ubuntu 24.04 LTS |
| CI/CD | GitHub Actions |

---

## Features

### Trading Engine
- **Dual-version signal system** — two independent strategies run on every market tick; a trade only fires when both agree
- **Proprietary ML model** — XGBoost classifier retrained weekly on fresh market data, no manual intervention
- **Paper trading mode** — full simulation using live prices with no real money at risk; switch to live with a single env var

### Risk Management
- Per-trade position sizing based on account balance
- Automatic daily and weekly loss limits — bot pauses if breached
- Volatility-adjusted stop losses — tighter in calm markets, wider in volatile conditions
- 2-stage trailing stop — locks in breakeven first, then trails price to protect profits
- Hard trade duration limit — no positions held overnight

### Platform
- **Live dashboard** — real-time candlestick chart (LightweightCharts), open position tracker, signal status, risk monitor, ML model info
- **Public performance page** — live paper-trading equity curve, win rate, Version A/B stats, trade close reasons
- **Full trade history** — every open/close logged with version tag, entry/exit price, P&L
- **Walk-forward backtesting** — run strategy against historical data, view Sharpe ratio, max drawdown, profit factor
- **4-step user onboarding** — disclaimer, API key setup, preferences, ready
- **2FA** — TOTP via Google Authenticator or Authy
- **Telegram alerts** — trade open/close, daily summary, admin digest
- **Admin dashboard** — user management, IB referral tracking, system health
- **Contact form** — submissions stored in DB and optionally emailed

### Billing
- 25% profit-share above a rolling high-watermark — no fee on losing months
- Monthly Stripe invoicing with 14-day payment window
- Bot auto-pauses on unpaid invoice, resumes on payment

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Cloudflare                           │
│              CDN  ·  DDoS protection  ·  DNS                │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTPS
┌──────────────────────────▼──────────────────────────────────┐
│                    Hetzner VPS (Ubuntu 24.04)               │
│                                                             │
│  ┌─────────────┐     ┌──────────────────────────────────┐  │
│  │    Nginx    │────▶│   Gunicorn (cryptobot.service)   │  │
│  │  :443/:80   │     │   Flask app  ·  REST API         │  │
│  └─────────────┘     └──────────────────────────────────┘  │
│                                    │                        │
│  ┌─────────────────────────────────▼──────────────────┐    │
│  │            Bot Loop (cryptobot-bot.service)         │    │
│  │                                                     │    │
│  │  Data Fetcher ──▶ Indicator Pipeline                │    │
│  │                          │                          │    │
│  │                   Signal Engine                     │    │
│  │                    ├── Version A (ML → Rules)       │    │
│  │                    └── Version B (Rules → ML)       │    │
│  │                          │                          │    │
│  │                   Risk Manager                      │    │
│  │                          │                          │    │
│  │                   Trade Executor                    │    │
│  │              (paper or live Kraken Futures)         │    │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌──────────────────────┐   ┌──────────────────────────┐   │
│  │  billing-cron.timer  │   │  check-payments.timer    │   │
│  │  (1st of month)      │   │  (daily)                 │   │
│  └──────────────────────┘   └──────────────────────────┘   │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │                   SQLite  ·  data/                   │  │
│  │   users  ·  trades  ·  settings  ·  contact msgs     │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

**Data flow:** Kraken Futures API → market data fetcher → indicator pipeline → dual signal engine → risk manager → order executor → SQLite → dashboard.

**Separation of concerns:** The trading bot (`cryptobot-bot.service`) and the web dashboard (`cryptobot.service`) run as separate systemd units. The bot writes to shared SQLite; the dashboard reads and serves it. Either can be restarted independently without interrupting the other.

---

## Project Structure

```
FlinkTrade/
│
├── app/                          # Flask application package
│   ├── __init__.py               # App factory, security headers, rate limiting
│   ├── routes.py                 # All HTTP routes — REST API + page rendering
│   ├── auth.py                   # Registration, login, 2FA, email verification
│   ├── crypto_keys.py            # Fernet AES-256 encryption for stored API keys
│   ├── trader.py                 # Paper/live trade execution and portfolio tracking
│   ├── kraken_trader.py          # Kraken Futures REST API client
│   ├── signals.py                # Combined signal engine — Version A + Version B
│   ├── rules_engine.py           # Multi-layer technical analysis rules system
│   ├── ml_model.py               # XGBoost model inference and feature pipeline
│   ├── indicators.py             # Technical indicator calculations
│   ├── fetcher.py                # Market data, news, fear & greed index
│   ├── risk_manager.py           # Real-time risk enforcement (position, daily, weekly)
│   ├── backtester.py             # Walk-forward backtesting engine
│   ├── profit_share.py           # High-watermark profit-share calculation + invoicing
│   ├── billing.py                # Stripe checkout and webhook handling
│   ├── ib_tracker.py             # IC Markets IB referral click tracking
│   └── contact.py                # Contact form — DB storage + SMTP delivery
│
├── templates/                    # Jinja2 HTML templates (Tailwind CSS, dark theme)
│   ├── base.html                 # Authenticated shell — sidebar, header, coin selector
│   ├── landing.html              # Public marketing homepage
│   ├── how_it_works.html         # Public signal + risk explainer
│   ├── performance.html          # Public live paper-trading results page
│   ├── pricing.html              # Public pricing page (25% profit-share)
│   ├── contact.html              # Public contact form
│   ├── signup.html               # Registration with full profile fields
│   ├── login.html                # Login with 2FA support
│   ├── onboarding.html           # 4-step post-signup wizard
│   ├── index.html                # Live trading dashboard
│   ├── portfolio.html            # Equity curve, drawdown, trade stats
│   ├── history.html              # Full trade log with filters
│   ├── markets.html              # Multi-coin market overview
│   ├── backtest.html             # Backtest runner and results viewer
│   ├── logs.html                 # Live bot log stream
│   ├── billing.html              # Invoice history and payment status
│   ├── settings.html             # Trading parameter configuration
│   ├── account.html              # Profile, password, 2FA, API keys
│   ├── admin.html                # Admin — users, IB stats, system health
│   └── legal/                    # Terms of Service, Privacy Policy, Risk Disclosure
│
├── static/
│   ├── css/style.css             # Component styles (sidebar, cards, buttons, charts)
│   └── js/
│       ├── main.js               # Shared state, coin/timeframe selector, bot controls
│       └── dashboard.js          # Chart rendering, signal polling, live data updates
│
├── deploy/                       # Production deployment — infrastructure as code
│   ├── setup.sh                  # One-command VPS provisioning
│   ├── update.sh                 # Zero-downtime deploy (git pull, pip install, restart)
│   ├── nginx.conf                # Nginx reverse proxy with SSL and security headers
│   ├── cryptobot.service         # Gunicorn web app systemd unit
│   ├── cryptobot-bot.service     # Trading bot systemd unit
│   ├── billing-cron.service      # Monthly profit-share invoice runner
│   ├── billing-cron.timer        # Fires 1st of month at 01:00 UTC
│   ├── check-payments.service    # Stripe payment status checker
│   └── check-payments.timer      # Fires daily at 08:00 UTC
│
├── config.py                     # Centralised config — all values from environment
├── main.py                       # WSGI entry point (Gunicorn / Flask dev server)
├── bot.py                        # Trading bot main loop
├── retrain.py                    # Weekly ML model retraining (cron: Sunday 01:00 UTC)
├── billing_cron.py               # Monthly invoice runner (called by systemd timer)
├── check_payments.py             # Stripe overdue payment checker
├── requirements.txt              # Python dependencies (pinned for production)
├── .env.example                  # Environment variable template — no real values
└── .gitignore                    # Excludes .env, data/, logs/, venv/, model artifacts
```

---

## Getting Started (Local)

**Requirements:** Python 3.12, WSL or Linux/macOS

```bash
# 1. Clone
git clone https://github.com/nhcp/FlinkTrade.git
cd FlinkTrade

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env

# Generate ENCRYPTION_KEY — run this, paste the output into .env
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# Generate SECRET_KEY — run this, paste the output into .env
python3 -c "import secrets; print(secrets.token_hex(32))"

nano .env

# 5. Start
bash run_dashboard.sh
```

App runs at `http://localhost:5000`

Default mode is **paper trading** — no real money, no exchange account needed. Switch to live by setting `TRADING_MODE=live` in `.env` and adding your Kraken Futures API keys.

---

## Deployment

### Infrastructure

| Component | Choice | Reason |
|---|---|---|
| VPS | Hetzner CX22 (2 vCPU, 4 GB RAM) | Cost-efficient, EU-based, fast disk I/O |
| OS | Ubuntu 24.04 LTS | Long-term support, well-documented |
| WSGI | Gunicorn (4 workers) | Production-grade, handles concurrent requests |
| Proxy | Nginx | SSL termination, gzip, security headers, rate limiting at edge |
| TLS | Let's Encrypt + Certbot | Auto-renewing certificates |
| CDN | Cloudflare | DDoS mitigation, global CDN, hides origin IP |
| Process | systemd | Native supervision, automatic restarts, journal logging |

### One-command setup

```bash
# On a fresh Hetzner Ubuntu 24.04 VPS (as root):
git clone https://github.com/nhcp/FlinkTrade.git /opt/flinktrade
cd /opt/flinktrade
bash deploy/setup.sh flinktrade.com your@email.com
```

This script:
1. Installs system packages (Python 3.12, Nginx, Certbot, UFW, Fail2ban)
2. Creates a `cryptobot` system user
3. Sets up Python virtual environment and installs dependencies
4. Writes `.env` from `.env.example` and auto-generates `ENCRYPTION_KEY` and `SECRET_KEY`
5. Installs and enables all systemd services
6. Configures Nginx reverse proxy
7. Issues Let's Encrypt SSL certificate
8. Registers weekly ML retrain cron job

### Cloudflare setup

1. Add `A` record pointing `flinktrade.com` → VPS IP, **proxy disabled** (grey cloud) during SSL issuance
2. Run `deploy/setup.sh` — Certbot issues the certificate
3. Enable Cloudflare proxy (orange cloud)
4. Set SSL/TLS mode to **Full (strict)**

### Deploying updates

```bash
bash deploy/update.sh
```

Pulls latest code, installs new dependencies, restarts both services with zero interruption to the running bot.

### Service management

```bash
# Live app logs
journalctl -u cryptobot -f

# Live bot logs
journalctl -u cryptobot-bot -f

# Service status
systemctl status cryptobot cryptobot-bot

# Restart web app only (does not stop the bot)
systemctl restart cryptobot
```

---

## Environment Variables

All configuration is injected via environment variables — no hardcoded secrets in source code. See [`.env.example`](.env.example) for the full annotated list.

| Group | Key variables |
|---|---|
| App | `APP_URL`, `SECRET_KEY`, `DOMAIN` |
| Security | `ENCRYPTION_KEY`, `ADMIN_PASSWORD` |
| Trading | `TRADING_MODE`, `KRAKEN_API_KEY`, `KRAKEN_API_SECRET` |
| Risk controls | `RISK_PER_TRADE`, `MAX_DAILY_LOSS`, `MAX_WEEKLY_LOSS` |
| Signal engine | see `.env.example` — values are proprietary |
| Notifications | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` |
| Contact form | `CONTACT_TO_EMAIL`, `SMTP_HOST`, `SMTP_USER`, `SMTP_PASS` |
| Billing | `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` |

**Production checklist:**
- [ ] `ENCRYPTION_KEY` freshly generated per environment — never reused or committed
- [ ] `SECRET_KEY` is a long random string — never a default value
- [ ] `ADMIN_PASSWORD` is a strong unique password
- [ ] `.env` is in `.gitignore` — run `git rm --cached .env` if accidentally staged
- [ ] `TRADING_MODE=live` only set after paper trading is verified profitable

---

## Security

| Control | Implementation |
|---|---|
| Secrets | All via environment variables — zero hardcoded values |
| API key storage | AES-256 Fernet symmetric encryption at rest |
| Passwords | Werkzeug PBKDF2 hashing |
| Sessions | Flask signed sessions with random `SECRET_KEY` |
| 2FA | TOTP (RFC 6238) via pyotp — compatible with any authenticator app |
| Rate limiting | Flask-Limiter — 5/min on login, 3/hr on signup, per-IP |
| Transport | TLS 1.2+ enforced via Nginx + Cloudflare Full Strict |
| Firewall | UFW — only ports 22, 80, 443 open |
| Brute force | Fail2ban on SSH |
| Security headers | `X-Frame-Options`, `X-Content-Type-Options`, `X-XSS-Protection` |
| Git hygiene | `.env`, `data/`, `*.db`, `*.pkl` all excluded from version control |
| Broker credentials | Multi-user MEXC/WEEX API keys — Fernet-encrypted per-field, live-verified before storage, never displayed after saving, audit-logged (`app/broker_credentials.py`) |

**⚠️ `ENCRYPTION_KEY` rotation is not implemented.** Both the legacy single-user
Kraken key store (`app/crypto_keys.py`) and the multi-user broker credential
store (`app/broker_credentials.py`, `user_broker_credentials` table) encrypt
every field with Fernet under this one key. If `ENCRYPTION_KEY` in `.env` is
ever changed, every already-stored ciphertext becomes permanently
undecryptable (`Fernet.decrypt` fails under a different key) — this is not a
theoretical edge case, it will silently break live trading for every
connected user. Rotating the key requires a migration that, in one pass:
decrypts every affected row under the OLD key, re-encrypts under the NEW
key, and only then lets the old key be discarded. That migration does not
exist yet — do not rotate `ENCRYPTION_KEY` in production without writing it
first.

---

## Disclaimer

Trading cryptocurrency futures involves significant risk of loss. Past performance is not indicative of future results. This platform is a technical tool — it does not constitute financial advice. Never trade with capital you cannot afford to lose entirely.

See [`/legal/risk`](https://flinktrade.com/legal/risk) for the full risk disclosure.

---

*Built with Python · Deployed on Hetzner · Protected by Cloudflare*
