# ─────────────────────────────────────────────
#  bot.py  —  Intraday scalping bot
#
#  - Checks all coins every BOT_INTERVAL_SECONDS
#  - One open position per coin (up to 3 at once)
#  - Auto closes ALL positions before EOD_CLOSE_TIME
#  - Paper trading by default (fake money, real prices)
# ─────────────────────────────────────────────

import time
import os
import signal
import sys
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.fetcher import get_candles, get_current_price
from app.indicators import run_all
from app.signals import generate_signal
from app.trader import open_trade, close_trade, close_all_positions, check_stop_loss_take_profit, get_portfolio, _log
import config
import json


def _load_saved_settings():
    """Override config values with whatever was saved in the Settings UI."""
    settings_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'settings.json')
    if not os.path.exists(settings_path):
        return
    try:
        with open(settings_path) as f:
            s = json.load(f)
        mapping = {
            'timeframe':       'TIMEFRAME',
            'risk_per_trade':  'RISK_PER_TRADE',
            'stop_loss_pct':   'STOP_LOSS_PCT',
            'take_profit_pct': 'TAKE_PROFIT_PCT',
            'rsi_oversold':    'RSI_OVERSOLD',
            'rsi_overbought':  'RSI_OVERBOUGHT',
        }
        for key, attr in mapping.items():
            if key in s:
                setattr(config, attr, s[key])
    except Exception as e:
        print(f"[Bot] Could not load saved settings: {e}")


def is_eod_close_time():
    """Return True if it's time to close all positions for the day."""
    if not getattr(config, 'INTRADAY_MODE', False):
        return False
    now_str  = datetime.now().strftime('%H:%M')
    eod_time = getattr(config, 'EOD_CLOSE_TIME', '23:30')
    return now_str >= eod_time


def run_bot():
    _load_saved_settings()   # apply settings saved from the UI
    _log("=" * 50)
    _log("CryptoBot started  [INTRADAY MODE]" if getattr(config, 'INTRADAY_MODE', False) else "CryptoBot started")
    _log(f"Coins: {config.COINS} | Timeframe: {config.TIMEFRAME}")
    _log(f"Risk: {config.RISK_PER_TRADE*100}%  SL: {config.STOP_LOSS_PCT*100}%  TP: {config.TAKE_PROFIT_PCT*100}%")
    if getattr(config, 'INTRADAY_MODE', False):
        _log(f"EOD close time: {getattr(config, 'EOD_CLOSE_TIME', '23:30')} (all positions closed daily)")
    _log("=" * 50)

    os.makedirs("data", exist_ok=True)
    with open("data/bot.pid", "w") as f:
        f.write(str(os.getpid()))

    def cleanup(signum, frame):
        _log("Bot stopping...")
        if os.path.exists("data/bot.pid"):
            os.remove("data/bot.pid")
        sys.exit(0)

    signal.signal(signal.SIGTERM, cleanup)
    signal.signal(signal.SIGINT, cleanup)

    eod_closed_today = False   # track if we already closed today

    while True:
        try:
            now = datetime.now()

            # Reset EOD flag at midnight
            if now.hour == 0 and now.minute < 2:
                eod_closed_today = False

            # ── End-of-day: close all open positions ──
            if is_eod_close_time() and not eod_closed_today:
                portfolio = get_portfolio()
                if portfolio['open_positions']:
                    _log("⏰ EOD close — closing all open positions")
                    results = close_all_positions(reason='eod_close')
                    for r in results:
                        if r.get('trade'):
                            t = r['trade']
                            _log(f"  EOD closed {t['symbol']} | PnL: ${t['pnl']}")
                    eod_closed_today = True
                else:
                    eod_closed_today = True
                _log(f"Sleeping {config.BOT_INTERVAL_SECONDS}s...")
                time.sleep(config.BOT_INTERVAL_SECONDS)
                continue

            portfolio = get_portfolio()
            open_syms = {p['symbol'] for p in portfolio['open_positions']}
            _log(f"Balance: ${portfolio['balance']} | Open: {list(open_syms) or 'none'} | Trades today: {portfolio['total_trades']}")

            for coin in config.COINS:
                _log(f"── {coin} ──")

                current_price = get_current_price(coin)
                if not current_price:
                    _log(f"  Could not fetch price for {coin}")
                    continue

                # Check SL / TP on this coin's position
                sl_tp = check_stop_loss_take_profit(coin, current_price)
                if sl_tp and sl_tp.get('status') == 'ok':
                    t = sl_tp['trade']
                    _log(f"  Auto-closed {coin}: {t['close_reason']} | PnL: ${t['pnl']}")
                    open_syms.discard(coin)
                    continue

                # Don't open new positions if already in this coin or near EOD
                if coin in open_syms:
                    _log(f"  Already in position — holding")
                    continue

                if is_eod_close_time():
                    _log(f"  Near EOD — no new trades")
                    continue

                # Fetch candles + generate signal
                df = get_candles(coin, interval=config.TIMEFRAME)
                if df is None:
                    continue

                _, latest = run_all(df)
                signal_data = generate_signal(latest)

                _log(f"  Signal: {signal_data['signal']} ({signal_data['strength']}) | RSI: {signal_data['rsi']} | Pattern: {signal_data['pattern']}")
                for reason in signal_data['reasons']:
                    _log(f"    → {reason}")

                if signal_data['signal'] == 'BUY':
                    result = open_trade(coin, 'BUY', current_price, signal_data)
                    if result['status'] == 'ok':
                        open_syms.add(coin)
                        _log(f"  ✅ Opened BUY trade")
                    else:
                        _log(f"  {result['message']}")

                elif signal_data['signal'] == 'SELL':
                    # Only short if SELL signal and coin is in open BUY — covered by SL/TP above
                    # For paper trading we skip short-selling
                    _log(f"  SELL signal — no long position to close")

            _log(f"Sleeping {config.BOT_INTERVAL_SECONDS}s...")
            time.sleep(config.BOT_INTERVAL_SECONDS)

        except Exception as e:
            _log(f"ERROR: {e}")
            time.sleep(10)


if __name__ == "__main__":
    run_bot()
