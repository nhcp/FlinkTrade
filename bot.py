import time
import os
import signal
import sys
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.fetcher import get_current_price, compute_atr
from app.signals import get_combined_signal
from app.trader import open_trade, close_trade, close_all_positions, check_stop_loss_take_profit, update_trailing_stop, get_portfolio, _log
from app.risk_manager import can_trade
from app.telegram import alert_bot_started, alert_bot_stopped, alert_risk_blocked, alert_daily_summary, alert_strategy_daily_summary
from app.risk_manager import get_daily_pnl
from app.strategy_lab import run_tick as strategy_lab_tick
import config
import json

from prometheus_client import start_http_server, Gauge, Counter

# ── Prometheus metrics ──────────────────────────────────────────────────
bot_last_heartbeat_timestamp = Gauge(
    "bot_last_heartbeat_timestamp",
    "Unix timestamp of the bot's last loop iteration"
)
bot_open_positions = Gauge(
    "bot_open_positions",
    "Number of currently open positions"
)
bot_balance_usd = Gauge(
    "bot_balance_usd",
    "Current portfolio balance in USD"
)
bot_trades_opened_total = Counter(
    "bot_trades_opened_total",
    "Total trades opened",
    ["side"]
)
bot_trades_closed_total = Counter(
    "bot_trades_closed_total",
    "Total trades closed",
    ["reason"]
)
bot_errors_total = Counter(
    "bot_errors_total",
    "Total unhandled errors caught in the main loop"
)


def _update_portfolio_metrics(portfolio):
    bot_open_positions.set(len(portfolio['open_positions']))
    bot_balance_usd.set(portfolio['balance'])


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


def _pid_is_running_bot(pid):
    """True if `pid` is alive and its cmdline looks like this same bot.py."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # process exists, just owned by another user — still alive
    try:
        with open(f'/proc/{pid}/cmdline', 'rb') as f:
            return b'bot.py' in f.read()
    except OSError:
        return True  # can't read cmdline (e.g. non-Linux) — assume alive to be safe


def _acquire_singleton_lock():
    """Refuse to start a second bot.py instance against the same state.
    A stray second process was found racing the systemd-managed one on
    June 23-24 2026, producing duplicate trade rows (S2/S3/S5)."""
    pid_path = "data/bot.pid"
    if os.path.exists(pid_path):
        try:
            existing_pid = int(open(pid_path).read().strip())
        except (ValueError, OSError):
            existing_pid = None
        if existing_pid is not None and _pid_is_running_bot(existing_pid):
            print(f"FATAL: bot.py already running as PID {existing_pid} (per {pid_path}). "
                  f"Refusing to start a second instance. If that PID is stale, remove {pid_path} and retry.")
            sys.exit(1)
    os.makedirs("data", exist_ok=True)
    with open(pid_path, "w") as f:
        f.write(str(os.getpid()))


def run_bot():
    _acquire_singleton_lock()
    _load_saved_settings()   # apply settings saved from the UI

    # Serve /metrics on its own port — bound to localhost only, Prometheus
    # scrapes it from the same box, it's never exposed to the internet.
    start_http_server(9200, addr='127.0.0.1')

    _log("=" * 50)
    _log("FlinkTrade bot started  [INTRADAY MODE]" if getattr(config, 'INTRADAY_MODE', False) else "FlinkTrade bot started")
    _log(f"Coins: {config.COINS} | Timeframe: {config.TIMEFRAME}")
    _log(f"Risk: {config.RISK_PER_TRADE*100}%  ATR SL: {config.ATR_SL_MULT}x  ATR TP: {config.ATR_TP_MULT}x  Max: {config.MAX_TRADE_HOURS}h")
    if getattr(config, 'INTRADAY_MODE', False):
        _log(f"EOD close time: {getattr(config, 'EOD_CLOSE_TIME', '23:30')} (all positions closed daily)")
    _log("=" * 50)
    portfolio = get_portfolio()
    _update_portfolio_metrics(portfolio)
    alert_bot_started(portfolio['balance'])

    def cleanup(signum, frame):
        _log("Bot stopping...")
        p = get_portfolio()
        alert_bot_stopped(p['balance'], p['total_pnl'])
        if os.path.exists("data/bot.pid"):
            os.remove("data/bot.pid")
        sys.exit(0)

    signal.signal(signal.SIGTERM, cleanup)
    signal.signal(signal.SIGINT, cleanup)

    eod_closed_today   = False
    daily_summary_sent = False
    last_summary_day   = None

    while True:
        try:
            now = datetime.now()
            bot_last_heartbeat_timestamp.set(time.time())

            # Reset daily flags at midnight
            if now.date() != last_summary_day:
                eod_closed_today   = False
                daily_summary_sent = False
                last_summary_day   = now.date()

            # Daily summary at 22:00 UTC
            if now.hour == 22 and now.minute < 1 and not daily_summary_sent:
                p = get_portfolio()
                alert_daily_summary({
                    'balance':    p['balance'],
                    'total_pnl':  p['total_pnl'],
                    'wins':       p['wins'],
                    'losses':     p['losses'],
                    'win_rate':   p['win_rate'],
                    'daily_pnl':  get_daily_pnl(),
                })
                try:
                    from app.strategy_lab import get_all_stats
                    alert_strategy_daily_summary(get_all_stats())
                except Exception:
                    pass
                daily_summary_sent = True

            # ── End-of-day: close all open positions ──
            if is_eod_close_time() and not eod_closed_today:
                portfolio = get_portfolio()
                _update_portfolio_metrics(portfolio)
                if portfolio['open_positions']:
                    _log("⏰ EOD close — closing all open positions")
                    results = close_all_positions(reason='eod_close')
                    for r in results:
                        if r.get('trade'):
                            t = r['trade']
                            bot_trades_closed_total.labels(reason='eod_close').inc()
                            _log(f"  EOD closed {t['symbol']} | PnL: ${t['pnl']}")
                    eod_closed_today = True
                else:
                    eod_closed_today = True
                _log(f"Sleeping {config.BOT_INTERVAL_SECONDS}s...")
                time.sleep(config.BOT_INTERVAL_SECONDS)
                continue

            portfolio = get_portfolio()
            _update_portfolio_metrics(portfolio)
            open_syms = {p['symbol'] for p in portfolio['open_positions']}
            _log(f"Balance: ${portfolio['balance']} | Open: {list(open_syms) or 'none'} | Trades today: {portfolio['total_trades']}")

            for coin in config.COINS:
                _log(f"── {coin} ──")

                current_price = get_current_price(coin)
                if not current_price:
                    _log(f"  Could not fetch price for {coin}")
                    continue

                atr = compute_atr(coin)

                # Advance trailing stop before SL/TP check
                trail = update_trailing_stop(coin, current_price, atr)
                if trail:
                    _log(f"  Trail SL → ${trail['stop_loss']:.4f} (peak: ${trail.get('peak_price', 0):.4f})")

                # Check SL / TP / max-duration on this coin's position
                sl_tp = check_stop_loss_take_profit(coin, current_price)
                if sl_tp and sl_tp.get('status') == 'ok':
                    t = sl_tp['trade']
                    bot_trades_closed_total.labels(reason=t.get('close_reason', 'unknown')).inc()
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

                # Risk gate 1: payment check — pause if invoice overdue > 14 days
                try:
                    from app.profit_share import is_bot_paused
                    if is_bot_paused(user_id=None):
                        _log(f"  🚫 Bot paused: unpaid profit-share invoice > {14} days")
                        alert_risk_blocked("Bot paused: profit-share invoice overdue")
                        continue
                except Exception:
                    pass

                # Risk gate 2: loss limits and position count
                risk = can_trade()
                if not risk['allowed']:
                    _log(f"  🚫 Risk gate: {risk['reason']}")
                    alert_risk_blocked(risk['reason'])
                    continue

                # Generate combined signal (fetches its own candles internally)
                signal_data = get_combined_signal(coin)

                ver = signal_data.get('version') or '—'
                _log(f"  Signal: {signal_data['signal']} (v{ver}) | {signal_data.get('reason', '')}")

                if signal_data['signal'] in ('BUY', 'SELL'):
                    side   = signal_data['signal']
                    result = open_trade(coin, side, current_price, signal_data, atr=atr)
                    if result['status'] == 'ok':
                        open_syms.add(coin)
                        bot_trades_opened_total.labels(side=side).inc()
                        _log(f"  ✅ Opened {side} trade (Version {ver}) | ATR: {atr}")
                    else:
                        _log(f"  {result['message']}")

            # Run all 10 Strategy Lab strategies (paper only)
            try:
                strategy_lab_tick()
            except Exception as e:
                _log(f"[StratLab] tick error: {e}")

            _log(f"Sleeping {config.BOT_INTERVAL_SECONDS}s...")
            time.sleep(config.BOT_INTERVAL_SECONDS)

        except Exception as e:
            bot_errors_total.inc()
            _log(f"ERROR: {e}")
            time.sleep(10)


if __name__ == "__main__":
    run_bot()
