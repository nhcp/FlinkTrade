# ─────────────────────────────────────────────
#  config.py  —  All settings in one place
#  Change values here, never touch other files
# ─────────────────────────────────────────────

# Coins to trade (Binance symbol format)
COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]

# Default coin for the dashboard
DEFAULT_COIN = "BTCUSDT"

# Timeframe for candles: 1m 5m 15m 1h 4h 1d
TIMEFRAME = "15m"

# How many candles to fetch for analysis
CANDLE_LIMIT = 200

# ── Risk Management ──────────────────────────
STARTING_BALANCE   = 10000   # Paper trading starting balance (USDT)
RISK_PER_TRADE     = 0.02    # Risk 2% of balance per trade
STOP_LOSS_PCT      = 0.015   # 1.5% stop loss
TAKE_PROFIT_PCT    = 0.03    # 3% take profit (2:1 reward/risk)

# ── Price Action Settings ────────────────────
SR_LOOKBACK        = 50      # Candles to look back for support/resistance
SR_TOLERANCE       = 0.003   # 0.3% tolerance when price "touches" S/R level
BREAKOUT_CONFIRM   = 2       # Candles price must close above/below level

# ── RSI Confirmation ─────────────────────────
RSI_PERIOD         = 14
RSI_OVERSOLD       = 35      # Below this = oversold (ok to buy)
RSI_OVERBOUGHT     = 65      # Above this = overbought (ok to sell)

# ── Volume Confirmation ──────────────────────
VOLUME_MA_PERIOD   = 20      # Volume moving average period
VOLUME_SPIKE_MULT  = 1.5     # Volume must be 1.5x average to confirm signal

# ── Binance Testnet ──────────────────────────
# Get free API keys at: https://testnet.binance.vision
TESTNET_API_KEY    = "your_testnet_api_key_here"
TESTNET_API_SECRET = "your_testnet_secret_here"
USE_TESTNET        = True    # True = paper trade, False = real money

# ── Telegram Alerts (optional) ───────────────
TELEGRAM_ENABLED   = False
TELEGRAM_BOT_TOKEN = "your_telegram_bot_token"
TELEGRAM_CHAT_ID   = "your_chat_id"

# ── App Settings ─────────────────────────────
BOT_INTERVAL_SECONDS = 30    # How often the bot checks for signals (seconds)
DATA_FILE            = "data/trades.json"
LOG_FILE             = "data/bot.log"

# ── Intraday / Day-trading Mode ───────────────
# When True: bot closes ALL open positions at EOD_CLOSE_TIME every day
# Good for scalping — never hold positions overnight
INTRADAY_MODE   = True
EOD_CLOSE_TIME  = "23:30"    # HH:MM  (your local time) — all positions force-closed here

# ── Email (for account verification) ─────────
# Gmail: enable 2FA → Google Account → Security → App Passwords → generate one
# Leave EMAIL_USER empty to use console/terminal mode (prints link instead of sending)
import os
EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
EMAIL_USER = os.getenv('EMAIL_USER', '')   # your Gmail address
EMAIL_PASS = os.getenv('EMAIL_PASS', '')   # Gmail App Password (not your login password)
APP_URL    = os.getenv('APP_URL',    'http://localhost:5000')
