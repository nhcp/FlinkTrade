# CryptoBot Pro

A full-stack crypto trading bot with a web dashboard — built with Python & Flask.

Paper trades automatically using real Binance price data. Supports intraday scalping, multi-coin positions, and end-of-day auto-close. No real money involved.

---

## Features

- **Auto-trading bot** — checks BTC, ETH, SOL every 30 seconds, opens/closes trades on signals
- **Intraday mode** — all positions force-closed at 23:30 daily (configurable)
- **Multi-position** — one trade per coin simultaneously (up to 3 at once)
- **Live dashboard** — price chart with 9 timeframes (1m → 1D), signal card, Fear & Greed index, crypto news
- **Portfolio tracker** — balance, P&L, win rate, open positions per user
- **Top 100 markets** — sortable/searchable CoinGecko table with live data
- **Coin detail pages** — chart, ATH/ATL, supply, community stats, developer activity, description
- **Bot logs viewer** — live log output with auto-scroll
- **Editable settings** — timeframe, risk %, stop loss, take profit, RSI levels, Telegram alerts
- **User accounts** — signup, login, email verification, per-user portfolio isolation
- **Mobile responsive** — hamburger sidebar, works on phones

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3, Flask |
| Database | SQLite (via `sqlite3`) |
| Price data | Binance public API |
| Market data | CoinGecko free API |
| Charts | LightweightCharts v3.8.0 |
| Frontend | Tailwind CSS, vanilla JS |
| Auth | bcrypt (werkzeug), Flask sessions |

---

## Project Structure

```
crypto-bot/
├── main.py                 # Entry point
├── bot.py                  # Auto-trading bot loop
├── config.py               # All settings
├── app/
│   ├── __init__.py         # Flask app factory
│   ├── routes.py           # All routes & API endpoints
│   ├── auth.py             # User auth + email verification
│   ├── trader.py           # Paper trading logic
│   ├── fetcher.py          # Binance + CoinGecko API
│   ├── indicators.py       # RSI, support/resistance, patterns
│   └── signals.py          # BUY/SELL/HOLD signal logic
├── templates/              # Jinja2 HTML templates
├── static/                 # CSS, JS
└── data/                   # SQLite DB, trade state, logs
```

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/crypto-bot.git
cd crypto-bot
```

### 2. Run setup

```bash
bash setup.sh
```

This creates a virtual environment and installs all dependencies.

### 3. Start the dashboard

```bash
bash run_dashboard.sh
```

Open `http://localhost:5000` in your browser.

### 4. Create an account

Sign up at `/signup`. A verification link will be printed to the terminal (or sent by email if configured).

---

## Configuration

Edit `config.py` to change trading parameters:

```python
TIMEFRAME        = "5m"     # Candle timeframe
RISK_PER_TRADE   = 0.01     # 1% of balance per trade
STOP_LOSS_PCT    = 0.005    # 0.5% stop loss
TAKE_PROFIT_PCT  = 0.01     # 1% take profit
RSI_OVERSOLD     = 40       # Buy signal threshold
RSI_OVERBOUGHT   = 60       # Sell signal threshold
INTRADAY_MODE    = True     # Close all positions daily
EOD_CLOSE_TIME   = "23:30"  # Force-close time (HH:MM)
```

You can also change settings live from the **Settings** page in the dashboard — no need to edit files.

### Email verification (optional)

For real email sending, set these in `config.py` or as environment variables:

```python
EMAIL_USER = "your@gmail.com"   # Gmail address
EMAIL_PASS = "xxxx xxxx xxxx"   # Gmail App Password (not login password)
```

To generate a Gmail App Password: Google Account → Security → 2-Step Verification → App Passwords.

If left empty, verification links are printed to the terminal instead.

---

## Trading Strategy

The bot uses a **price action + RSI + volume** approach:

| Step | What it checks |
|------|---------------|
| PRIMARY | Support/resistance breakouts + candlestick patterns (Hammer, Engulfing) |
| CONFIRM | RSI — avoids buying when overbought, selling when oversold |
| CONFIRM | Volume spike — must be 1.5× the 20-candle average |

A score of **≥ 3** is required to open a trade. Risk:Reward ratio is 1:2 (stop loss is half of take profit).

> This is a paper trading project for learning purposes. Past performance in simulation does not guarantee real market results.

---

## How to Use

1. **Start the dashboard** — `bash run_dashboard.sh`
2. **Sign up and verify** your email (link in terminal)
3. **Configure settings** — go to Settings, adjust timeframe and risk parameters, Save
4. **Start the bot** — click "Start Bot" in the sidebar
5. **Monitor** — watch Bot Logs for live activity, check Portfolio for results
6. **Stop** — click "Stop Bot" or let it auto-close at EOD

---

## Screenshots

| Dashboard | Markets | Coin Detail |
|-----------|---------|-------------|
| Live chart + signal | Top 100 coins | ATH, supply, dev stats |

---

## Requirements

- Python 3.8+
- Internet connection (for Binance + CoinGecko APIs)
- No API keys needed for paper trading

---

## License

MIT — free to use and modify.

---

Built as a learning project for the [Ironhack](https://www.ironhack.com) DevOps bootcamp prep.
