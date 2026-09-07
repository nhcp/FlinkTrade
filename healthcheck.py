import config
from app.fetcher import get_current_price, compute_atr
from app.rules_engine import get_signal as rules_signal
from app.ml_model import get_model_info, get_signal as ml_signal
from app.signals import get_combined_signal
from app.trader import get_portfolio, get_version_stats
from app.risk_manager import get_risk_status
from app.backtester import run_backtest
import bot  # import check

PASS = "✅"
FAIL = "❌"
WARN = "⚠️ "

def chk(label, val, ok=True):
    icon = PASS if ok else FAIL
    print(f"  {icon} {label}: {val}")

print("=" * 50)
print(" FlinkTrade — Health Check")
print("=" * 50)

print("\n[1] LIVE DATA")
price = get_current_price()
atr   = compute_atr()
chk("BTC price",  f"${price:,.2f}" if price else "FAILED", bool(price))
chk("ATR(14)",    f"${atr:.2f}"    if atr   else "FAILED", bool(atr))

print("\n[2] ML MODEL")
info = get_model_info()
chk("Loaded",   info.get("loaded"), info.get("loaded"))
chk("Model",    info.get("model_name", "none"))
chk("Accuracy", info.get("accuracy", "n/a"))
chk("Samples",  info.get("n_samples", "n/a"))

print("\n[3] SIGNALS")
rs = rules_signal()
ms = ml_signal()
cs = get_combined_signal()
chk("Rules signal",    rs.get("signal"))
chk("Rules blocked",   rs.get("blocked_reason") or "none")
chk("ML signal",       ms.get("signal"))
chk("ML raw",          ms.get("raw_signal"))
chk("ML confidence",   ms.get("confidence"))
chk("Combined signal", cs.get("signal"))
chk("Version",         cs.get("version") or "none (HOLD)")

print("\n[4] RISK STATUS")
risk = get_risk_status()
chk("Can trade",   risk["allowed"], risk["allowed"])
chk("Block reason", risk.get("block_reason") or "none")
chk("Daily PnL",   f"${risk['daily_pnl']} / ${risk['daily_limit']}")
chk("Open pos",    f"{risk['open_positions']} / {risk['max_positions']}")
chk("Balance",     f"${risk['balance']}")
chk("Drawdown",    f"{risk['drawdown_pct']}%")

print("\n[5] PORTFOLIO")
p = get_portfolio()
chk("Balance",     f"${p['balance']}")
chk("Total PnL",   f"${p['total_pnl']}")
chk("Win rate",    f"{p['win_rate']}%")
chk("Trades",      p['total_trades'])
vs = get_version_stats()
for ver, s in vs.items():
    chk(f"Version {ver}", f"{s['trades']} trades / PnL ${s['pnl']} / {s['win_rate']}% WR")

print("\n[6] CONFIG")
chk("Trading mode",  config.TRADING_MODE)
chk("ATR SL mult",   f"{config.ATR_SL_MULT}x")
chk("ATR TP mult",   f"{config.ATR_TP_MULT}x")
chk("Max hours",     f"{config.MAX_TRADE_HOURS}h")
chk("ML threshold",  config.ML_CONFIDENCE_THRESHOLD)
chk("Telegram",      config.TELEGRAM_ENABLED)
chk("Max positions", config.MAX_OPEN_POSITIONS)

print("\n[7] ATR SETTINGS")
ok_atr = config.ATR_SL_MULT == 2.0 and config.ATR_TP_MULT == 4.0
chk("SL multiplier", f"{config.ATR_SL_MULT}x (plan: 2.0x)", ok_atr)
chk("TP multiplier", f"{config.ATR_TP_MULT}x (plan: 4.0x)", ok_atr)
chk("Trailing: breakeven", f"{config.TRAILING_BREAKEVEN_MULT}x ATR")
chk("Trailing: trail start", f"{config.TRAILING_START_MULT}x ATR")
chk("Trailing: trail dist",  f"{config.TRAILING_SL_MULT}x ATR")

print("\n" + "=" * 50)
print(" REMAINING FROM ORIGINAL PLAN (not yet built)")
print("=" * 50)
remaining = [
    "Step 10: Dashboard UI — Version A/B panel, risk status panel, ML info panel",
    "Step 12: Profit-share system (50%, high watermark, billing_cron.py)",
    "Step 13: IC Markets IB referral tracker",
    "Step 14: Landing page + /how-it-works page",
    "Step 16: billing_cron.py + check_payments.py",
    "Step 17: 2FA (pyotp), API key encryption (Fernet)",
    "Step 20: Public performance page (/performance)",
    "Step 21: User onboarding flow (4 steps)",
    "Step 22: Legal pages (terms, privacy, risk disclosure)",
]
for item in remaining:
    print(f"  [ ] {item}")

print()
