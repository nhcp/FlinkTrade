# ─────────────────────────────────────────────────────────────────────────────
#  telegram.py  —  Rich Telegram alert messages
#
#  All functions are no-ops when TELEGRAM_ENABLED=false (safe default).
#  Enable in .env: TELEGRAM_ENABLED=true + TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID
# ─────────────────────────────────────────────────────────────────────────────

import sys
import os
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config


def send(text: str) -> bool:
    """Send a plain text message. Returns True on success."""
    if not config.TELEGRAM_ENABLED:
        return False
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        return False
    try:
        import requests
        url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
        r   = requests.post(url, json={
            'chat_id':    config.TELEGRAM_CHAT_ID,
            'text':       text,
            'parse_mode': 'HTML',
        }, timeout=5)
        return r.ok
    except Exception:
        return False


def _dur(entry_time_iso: str) -> str:
    """Human-readable duration since entry_time."""
    try:
        entry = datetime.fromisoformat(entry_time_iso)
        secs  = int((datetime.now() - entry).total_seconds())
        h, r  = divmod(secs, 3600)
        m     = r // 60
        return f"{h}h {m}m" if h else f"{m}m"
    except Exception:
        return "?"


def _fmt(n: float, decimals: int = 2) -> str:
    return f"{n:,.{decimals}f}"


# ── Trade alerts ──────────────────────────────────────────────────────────────

def alert_trade_opened(trade: dict):
    """Rich message when a trade is opened."""
    side    = trade.get('side', '?')
    side_emoji = '📈' if side == 'BUY' else '📉'
    direction  = 'LONG' if side == 'BUY' else 'SHORT'
    version    = trade.get('version') or '—'
    atr        = trade.get('atr')
    sl         = trade.get('stop_loss', 0)
    tp         = trade.get('take_profit', 0)
    entry      = trade.get('entry_price', 0)
    symbol     = trade.get('symbol', '?')
    reason     = ''
    if trade.get('reasons'):
        reason = trade['reasons'][0] if isinstance(trade['reasons'], list) else str(trade.get('reasons', ''))

    sl_dist = abs(entry - sl)
    tp_dist = abs(tp - entry)

    lines = [
        f"{side_emoji} <b>TRADE OPENED</b>",
        "━━━━━━━━━━━━━━━━",
        f"Pair:     {symbol}",
        f"Side:     {direction}  (Version {version})",
        f"Entry:    ${_fmt(entry)}",
        f"Stop:     ${_fmt(sl)}  (-${_fmt(sl_dist)})",
        f"Target:   ${_fmt(tp)}  (+${_fmt(tp_dist)})",
    ]
    if atr:
        lines.append(f"ATR(14):  ${_fmt(atr)}")
    if reason:
        lines += ["━━━━━━━━━━━━━━━━", f"Signal: {reason}"]

    send('\n'.join(lines))


def alert_trade_closed(trade: dict, balance: float):
    """Rich message when a trade is closed."""
    pnl       = trade.get('pnl', 0)
    pnl_pct   = trade.get('pnl_pct', 0)
    side      = trade.get('side', '?')
    direction = 'LONG' if side == 'BUY' else 'SHORT'
    version   = trade.get('version') or '—'
    reason    = trade.get('close_reason', '?').replace('_', ' ')
    dur       = _dur(trade.get('entry_time', ''))

    if pnl > 0:
        emoji = '✅'
        pnl_str = f"+${_fmt(pnl)}  (+{_fmt(pnl_pct)}%)"
    elif pnl < 0:
        emoji = '❌'
        pnl_str = f"-${_fmt(abs(pnl))}  ({_fmt(pnl_pct)}%)"
    else:
        emoji = '➖'
        pnl_str = f"$0.00"

    lines = [
        f"{emoji} <b>TRADE CLOSED</b>  [{reason}]",
        "━━━━━━━━━━━━━━━━",
        f"Pair:     {trade.get('symbol', '?')}",
        f"Side:     {direction}  (Version {version})",
        f"Entry:    ${_fmt(trade.get('entry_price', 0))}",
        f"Exit:     ${_fmt(trade.get('exit_price', 0))}",
        f"PnL:      {pnl_str}",
        f"Duration: {dur}",
        "━━━━━━━━━━━━━━━━",
        f"Balance:  ${_fmt(balance)}",
    ]
    send('\n'.join(lines))


# ── Risk alerts ───────────────────────────────────────────────────────────────

def alert_risk_blocked(reason: str):
    send(f"🚫 <b>TRADING BLOCKED</b>\n{reason}")


def alert_daily_loss_warning(daily_pnl: float, limit: float):
    pct = round(daily_pnl / limit * 100, 1) if limit else 0
    send(
        f"⚠️ <b>DAILY LOSS WARNING</b>\n"
        f"Today's P&L: -${_fmt(abs(daily_pnl))}\n"
        f"Limit:       ${_fmt(abs(limit))}  ({pct}% used)"
    )


# ── Bot lifecycle ─────────────────────────────────────────────────────────────

def alert_bot_started(balance: float, mode: str = None):
    mode = mode or config.TRADING_MODE
    send(
        f"🤖 <b>FlinkTrade bot started</b>\n"
        f"Mode:      {mode.upper()}\n"
        f"Coins:     {', '.join(config.COINS)}\n"
        f"Timeframe: {config.TIMEFRAME}\n"
        f"Balance:   ${_fmt(balance)}"
    )


def alert_bot_stopped(balance: float, total_pnl: float):
    emoji = '📈' if total_pnl >= 0 else '📉'
    send(
        f"🛑 <b>FlinkTrade bot stopped</b>\n"
        f"Balance:   ${_fmt(balance)}\n"
        f"Total PnL: {emoji} ${_fmt(total_pnl)}"
    )


# ── Daily summary ─────────────────────────────────────────────────────────────

def alert_daily_summary(stats: dict):
    """
    stats keys: balance, total_pnl, wins, losses, win_rate, daily_pnl
    """
    daily = stats.get('daily_pnl', 0)
    emoji = '📈' if daily >= 0 else '📉'
    send(
        f"{emoji} <b>Daily Summary</b>\n"
        "━━━━━━━━━━━━━━━━\n"
        f"Balance:   ${_fmt(stats.get('balance', 0))}\n"
        f"Today P&L: ${_fmt(daily)}\n"
        f"Total P&L: ${_fmt(stats.get('total_pnl', 0))}\n"
        f"Trades:    {stats.get('wins', 0)}W / {stats.get('losses', 0)}L "
        f"({stats.get('win_rate', 0)}% win rate)"
    )


# ── Strategy Lab alerts ───────────────────────────────────────────────────────

def alert_strategy_trade_opened(trade: dict, strategy_name: str):
    """Alert when Strategy Lab opens a position."""
    side    = trade.get('side', '?')
    emoji   = '📈' if side == 'BUY' else '📉'
    direct  = 'LONG' if side == 'BUY' else 'SHORT'
    symbol  = trade.get('symbol', '?').replace('PI_', '').replace('PF_', '').replace('USD', '/USD')
    entry   = trade.get('entry_price', 0)
    sl      = trade.get('stop_loss', 0)
    tp      = trade.get('take_profit', 0)
    send(
        f"{emoji} <b>Lab: Position Opened</b>\n"
        "━━━━━━━━━━━━━━━━\n"
        f"Strategy: {strategy_name}\n"
        f"Pair:     {symbol}\n"
        f"Side:     {direct}\n"
        f"Entry:    ${_fmt(entry)}\n"
        f"Stop:     ${_fmt(sl)}\n"
        f"Target:   ${_fmt(tp)}"
    )


def alert_strategy_trade_closed(trade: dict, strategy_name: str, balance: float):
    """Alert when Strategy Lab closes a position."""
    pnl    = trade.get('pnl', 0)
    symbol = trade.get('symbol', '?').replace('PI_', '').replace('PF_', '').replace('USD', '/USD')
    reason = trade.get('close_reason', '?').replace('_', ' ')
    dur    = _dur(trade.get('entry_time', ''))
    if pnl > 0:
        emoji   = '✅'
        pnl_str = f"+${_fmt(pnl)}"
    elif pnl < 0:
        emoji   = '❌'
        pnl_str = f"-${_fmt(abs(pnl))}"
    else:
        emoji   = '➖'
        pnl_str = "$0.00"
    send(
        f"{emoji} <b>Lab: Position Closed</b>  [{reason}]\n"
        "━━━━━━━━━━━━━━━━\n"
        f"Strategy: {strategy_name}\n"
        f"Pair:     {symbol}\n"
        f"P&L:      {pnl_str}\n"
        f"Duration: {dur}\n"
        f"Balance:  ${_fmt(balance)}"
    )


def alert_strategy_daily_summary(strategies: list):
    """Daily digest of all 10 strategy lab results."""
    if not strategies:
        return
    total_pnl = sum(s.get('total_pnl', 0) for s in strategies)
    active    = sum(1 for s in strategies if s.get('is_active'))
    best      = max(strategies, key=lambda s: s.get('total_pnl', 0))
    emoji     = '📈' if total_pnl >= 0 else '📉'

    lines = [
        f"{emoji} <b>Strategy Lab Daily</b>",
        "━━━━━━━━━━━━━━━━",
        f"Combined P&L: {'+' if total_pnl >= 0 else ''}{_fmt(total_pnl)}",
        f"Active:       {active}/10",
        f"Best:         {best.get('name','?')} (${_fmt(best.get('total_pnl',0))})",
        "━━━━━━━━━━━━━━━━",
    ]
    for s in sorted(strategies, key=lambda x: -x.get('total_pnl', 0)):
        pnl  = s.get('total_pnl', 0)
        mark = '▲' if pnl >= 0 else '▼'
        lines.append(f"{mark} {s.get('name','?'):22s}  {('+' if pnl >= 0 else '')}{_fmt(pnl)}")
    send('\n'.join(lines))
