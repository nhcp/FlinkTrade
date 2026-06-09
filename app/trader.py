import json, os
from datetime import datetime
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _data_file(user_id=None):
    if user_id:
        return os.path.join(BASE_DIR, 'data', 'users', str(user_id), 'state.json')
    return os.path.join(BASE_DIR, config.DATA_FILE)


def _load_state(user_id=None):
    path = _data_file(user_id)
    if os.path.exists(path):
        with open(path, 'r') as f:
            state = json.load(f)
        # Migrate old single-position format → positions dict
        if 'position' in state and 'positions' not in state:
            old = state.pop('position')
            state['positions'] = {old['symbol']: old} if old else {}
        state.setdefault('positions', {})
        return state
    return {
        'balance':      config.STARTING_BALANCE,
        'positions':    {},       # {symbol: trade_dict}
        'trades':       [],
        'peak_balance': config.STARTING_BALANCE,
    }


def _save_state(state, user_id=None):
    path = _data_file(user_id)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        json.dump(state, f, indent=2, default=str)


def get_portfolio(user_id=None):
    state  = _load_state(user_id)
    trades = state['trades']

    wins      = [t for t in trades if t.get('pnl', 0) > 0]
    losses    = [t for t in trades if t.get('pnl', 0) <= 0]
    total_pnl = sum(t.get('pnl', 0) for t in trades)

    unrealised = 0
    open_positions = list(state['positions'].values())
    for pos in open_positions:
        from app.fetcher import get_current_price
        current = get_current_price(pos['symbol'])
        if current:
            if pos['side'] == 'BUY':
                unrealised += (current - pos['entry_price']) * pos['quantity']
            else:
                unrealised += (pos['entry_price'] - current) * pos['quantity']

    # Keep open_position as single value for backwards compat with old UI
    first_pos = open_positions[0] if open_positions else None

    return {
        'balance':          round(state['balance'], 2),
        'starting_balance': config.STARTING_BALANCE,
        'total_pnl':        round(total_pnl, 2),
        'total_pnl_pct':    round((total_pnl / config.STARTING_BALANCE) * 100, 2),
        'unrealised_pnl':   round(unrealised, 2),
        'total_trades':     len(trades),
        'wins':             len(wins),
        'losses':           len(losses),
        'win_rate':         round((len(wins) / len(trades) * 100) if trades else 0, 1),
        'best_trade':       round(max((t.get('pnl', 0) for t in trades), default=0), 2),
        'worst_trade':      round(min((t.get('pnl', 0) for t in trades), default=0), 2),
        'open_position':    first_pos,           # legacy — first open position
        'open_positions':   open_positions,      # all open positions
    }


def open_trade(symbol, side, price, signal_data, user_id=None):
    state = _load_state(user_id)

    if symbol in state['positions']:
        return {'status': 'error', 'message': f'Already in a {symbol} trade'}

    balance  = state['balance']
    risk_amt = balance * config.RISK_PER_TRADE

    if side == 'BUY':
        stop_loss   = price * (1 - config.STOP_LOSS_PCT)
        take_profit = price * (1 + config.TAKE_PROFIT_PCT)
    else:
        stop_loss   = price * (1 + config.STOP_LOSS_PCT)
        take_profit = price * (1 - config.TAKE_PROFIT_PCT)

    risk_per_unit = abs(price - stop_loss)
    quantity      = round(risk_amt / risk_per_unit, 6)

    trade = {
        'id':          len(state['trades']) + 1,
        'symbol':      symbol,
        'side':        side,
        'entry_price': price,
        'quantity':    quantity,
        'stop_loss':   round(stop_loss, 4),
        'take_profit': round(take_profit, 4),
        'entry_time':  datetime.now().isoformat(),
        'signal':      signal_data.get('signal'),
        'reasons':     signal_data.get('reasons', []),
        'strength':    signal_data.get('strength'),
    }

    state['positions'][symbol] = trade
    _save_state(state, user_id)
    _log(f"OPENED {side} {symbol} @ ${price:.4f} | SL: ${stop_loss:.4f} | TP: ${take_profit:.4f} | Qty: {quantity}")
    _send_telegram(f"🟢 OPENED {side} {symbol}\nEntry: ${price:.4f}\nSL: ${stop_loss:.4f} | TP: ${take_profit:.4f}")
    return {'status': 'ok', 'trade': trade}


def close_trade(symbol, current_price, reason='manual', user_id=None):
    state = _load_state(user_id)

    pos = state['positions'].get(symbol)
    if not pos:
        return {'status': 'error', 'message': f'No open position for {symbol}'}

    if pos['side'] == 'BUY':
        pnl = (current_price - pos['entry_price']) * pos['quantity']
    else:
        pnl = (pos['entry_price'] - current_price) * pos['quantity']

    closed = {
        **pos,
        'exit_price':   current_price,
        'exit_time':    datetime.now().isoformat(),
        'pnl':          round(pnl, 2),
        'pnl_pct':      round((pnl / (pos['entry_price'] * pos['quantity'])) * 100, 2),
        'close_reason': reason,
    }

    state['trades'].append(closed)
    state['balance']      = round(state['balance'] + pnl, 2)
    del state['positions'][symbol]
    state['peak_balance'] = max(state['peak_balance'], state['balance'])
    _save_state(state, user_id)

    emoji = '✅' if pnl > 0 else '❌'
    _log(f"CLOSED {pos['side']} {symbol} @ ${current_price:.4f} | PnL: ${pnl:.2f} ({closed['pnl_pct']}%) | {reason}")
    _send_telegram(f"{emoji} CLOSED {pos['side']} {symbol}\nExit: ${current_price:.4f}\nPnL: ${pnl:.2f}")
    return {'status': 'ok', 'trade': closed}


def close_all_positions(reason='eod_close', user_id=None):
    """Close every open position — used for end-of-day intraday close."""
    from app.fetcher import get_current_price
    state   = _load_state(user_id)
    symbols = list(state['positions'].keys())
    results = []
    for symbol in symbols:
        price = get_current_price(symbol)
        if price:
            result = close_trade(symbol, price, reason=reason, user_id=user_id)
            results.append(result)
            state = _load_state(user_id)  # reload after each close
    return results


def check_stop_loss_take_profit(symbol, current_price, user_id=None):
    state = _load_state(user_id)
    pos   = state['positions'].get(symbol)
    if not pos:
        return None

    if pos['side'] == 'BUY':
        if current_price <= pos['stop_loss']:
            return close_trade(symbol, current_price, reason='stop_loss', user_id=user_id)
        if current_price >= pos['take_profit']:
            return close_trade(symbol, current_price, reason='take_profit', user_id=user_id)
    else:
        if current_price >= pos['stop_loss']:
            return close_trade(symbol, current_price, reason='stop_loss', user_id=user_id)
        if current_price <= pos['take_profit']:
            return close_trade(symbol, current_price, reason='take_profit', user_id=user_id)
    return None


def get_trades(limit=50, user_id=None):
    state = _load_state(user_id)
    return list(reversed(state['trades']))[:limit]


def reset_paper_account(user_id=None):
    state = {
        'balance':      config.STARTING_BALANCE,
        'positions':    {},
        'trades':       [],
        'peak_balance': config.STARTING_BALANCE,
    }
    _save_state(state, user_id)
    return {'status': 'ok', 'message': 'Paper account reset'}


def _log(message):
    os.makedirs(os.path.join(BASE_DIR, 'data'), exist_ok=True)
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    line = f"[{timestamp}] {message}\n"
    print(line.strip())
    with open(os.path.join(BASE_DIR, config.LOG_FILE), 'a') as f:
        f.write(line)


def _send_telegram(message):
    if not config.TELEGRAM_ENABLED:
        return
    import requests
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        requests.post(url, json={'chat_id': config.TELEGRAM_CHAT_ID, 'text': message}, timeout=5)
    except:
        pass
