# ─────────────────────────────────────────────
#  config.py  —  All settings in one place
#  Secrets loaded from .env — never hardcode keys
# ─────────────────────────────────────────────

import os
from dotenv import load_dotenv
load_dotenv()

# ── Kraken Futures (BTC only) ─────────────────
KRAKEN_SYMBOL  = "PI_XBTUSD"    # BTC/USD perpetual futures
DEFAULT_COIN   = "PI_XBTUSD"
COINS          = ["PI_XBTUSD", "PI_ETHUSD", "PF_SOLUSD"]  # Version B trades all 3; Version A is BTC-only

# Trading mode: "paper" (safe default) or "live"
TRADING_MODE   = os.getenv("TRADING_MODE", "paper")

# Kraken API credentials (only needed for live trading — Step 7)
KRAKEN_API_KEY    = os.getenv("KRAKEN_API_KEY", "")
KRAKEN_API_SECRET = os.getenv("KRAKEN_API_SECRET", "")

# ── Timeframes ────────────────────────────────
TIMEFRAME    = "5m"   # signal timeframe (5 min candles)
TIMEFRAME_1H = "1h"   # trend filter timeframe
CANDLE_LIMIT = 200    # how many candles to fetch

# ── Risk Management ───────────────────────────
STARTING_BALANCE    = 1000
RISK_PER_TRADE      = float(os.getenv("RISK_PER_TRADE", "0.01"))   # 1% per trade
MAX_DAILY_LOSS      = float(os.getenv("MAX_DAILY_LOSS", "0.03"))    # 3% daily max loss
MAX_WEEKLY_LOSS     = float(os.getenv("MAX_WEEKLY_LOSS", "0.08"))   # 8% weekly max loss
MAX_OPEN_POSITIONS  = int(os.getenv("MAX_OPEN_POSITIONS", "3"))     # max concurrent trades
STOP_LOSS_PCT       = 0.015   # fallback only — used when ATR unavailable
TAKE_PROFIT_PCT     = 0.03    # fallback only — used when ATR unavailable

# ── ATR-based SL/TP + Trailing Stop ───────────
ATR_PERIOD              = int(os.getenv("ATR_PERIOD", "14"))
ATR_SL_MULT             = float(os.getenv("ATR_SL_MULT", "2.0"))             # SL = entry ± 2×ATR
ATR_TP_MULT             = float(os.getenv("ATR_TP_MULT", "4.0"))             # TP = entry ± 4×ATR  (1:2 RR)
TRAILING_BREAKEVEN_MULT = float(os.getenv("TRAILING_BREAKEVEN_MULT", "2.0")) # move SL to entry after 2×ATR profit
TRAILING_START_MULT     = float(os.getenv("TRAILING_START_MULT", "3.0"))     # start trailing after 3×ATR profit
TRAILING_SL_MULT        = float(os.getenv("TRAILING_SL_MULT", "1.0"))        # trail at 1×ATR behind current price

# ── Trading Hours (UTC) ───────────────────────
TRADING_START_HOUR  = int(os.getenv("TRADING_START_HOUR", "8"))
TRADING_END_HOUR    = int(os.getenv("TRADING_END_HOUR", "22"))
MAX_TRADE_HOURS     = int(os.getenv("MAX_TRADE_HOURS", "6"))
CHECK_TRADE_HOURS   = int(os.getenv("CHECK_TRADE_HOURS", "4"))

# ── Price Action Settings ─────────────────────
SR_LOOKBACK       = 50
SR_TOLERANCE      = 0.003
BREAKOUT_CONFIRM  = 2

# ── RSI ───────────────────────────────────────
RSI_PERIOD    = 14
RSI_OVERSOLD  = 40
RSI_OVERBOUGHT = 60

# ── Volume Confirmation ───────────────────────
VOLUME_MA_PERIOD  = 20
VOLUME_SPIKE_MULT = float(os.getenv("VOLUME_SPIKE_MULT", "1.5"))

# ── ML Settings ───────────────────────────────
ML_CONFIDENCE_THRESHOLD = float(os.getenv("ML_CONFIDENCE_THRESHOLD", "0.65"))
ML_CONFIRM_THRESHOLD    = float(os.getenv("ML_CONFIRM_THRESHOLD", "0.55"))

# ── Telegram Alerts ───────────────────────────
TELEGRAM_ENABLED   = os.getenv("TELEGRAM_ENABLED", "false").lower() == "true"
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "")

# ── App Settings ──────────────────────────────
BOT_INTERVAL_SECONDS = 30
DATA_FILE            = "data/trades.json"
LOG_FILE             = "data/bot.log"

# Server's outbound/public IP — shown to users during the broker-key connect
# flow so they can allowlist it on their exchange account. Defaults to this
# deployment's known IP (see CLAUDE.md "Server" section); override via .env
# if the app ever moves hosts.
SERVER_PUBLIC_IP = os.getenv("SERVER_PUBLIC_IP", "167.233.85.154")

# ── Email (Resend.com) ────────────────────────
RESEND_API_KEY              = os.getenv("RESEND_API_KEY", "")
EMAIL_FROM                  = os.getenv("EMAIL_FROM", "FlinkTrade <noreply@flinktrade.com>")
APP_URL                     = os.getenv("APP_URL", "http://localhost:5000")
EMAIL_VERIFICATION_REQUIRED = os.getenv("EMAIL_VERIFICATION_REQUIRED", "true").lower() == "true"

# ── Backward-compat stubs (UI settings form still reads these) ────────────────
USE_TESTNET    = True   # replaced by TRADING_MODE
INTRADAY_MODE  = False  # replaced by MAX_TRADE_HOURS
EOD_CLOSE_TIME = "23:30"
TESTNET_API_KEY    = ""
TESTNET_API_SECRET = ""
