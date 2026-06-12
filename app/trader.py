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


def open_trade(symbol, side, price, signal_data, atr=None, user_id=None):
    state = _load_state(user_id)

    if symbol in state['positions']:
        return {'status': 'error', 'message': f'Already in a {symbol} trade'}

    balance  = state['balance']
    risk_amt = balance * config.RISK_PER_TRADE

    # ATR-based SL/TP (preferred) — falls back to percentage if ATR unavailable
    if atr and atr > 0:
        sl_dist = atr * config.ATR_SL_MULT
        tp_dist = atr * config.ATR_TP_MULT
    else:
        sl_dist = price * config.STOP_LOSS_PCT
        tp_dist = price * config.TAKE_PROFIT_PCT

    if side == 'BUY':
        stop_loss   = price - sl_dist
        take_profit = price + tp_dist
    else:   # SHORT
        stop_loss   = price + sl_dist
        take_profit = price - tp_dist

    quantity = round(risk_amt / sl_dist, 6)

    trade = {
        'id':           len(state['trades']) + 1,
        'symbol':       symbol,
        'side':         side,
        'entry_price':  price,
        'quantity':     quantity,
        'stop_loss':    round(stop_loss, 4),
        'take_profit':  round(take_profit, 4),
        'entry_time':   datetime.now().isoformat(),
        'signal':       signal_data.get('signal'),
        'version':      signal_data.get('version'),
        'reasons':      signal_data.get('reasons', []),
        'strength':     signal_data.get('strength'),
        'atr':          round(atr, 4) if atr else None,
        'peak_price':   price,      # tracks best price for trailing stop
        'trail_active': False,      # True once profit >= TRAILING_START_MULT × ATR
    }

    state['positions'][symbol] = trade
    _save_state(state, user_id)
    atr_str = f" ATR: {atr:.2f}" if atr else ""
    _log(f"OPENED {side} {symbol} @ ${price:.4f} | SL: ${stop_loss:.4f} | TP: ${take_profit:.4f} | Qty: {quantity}{atr_str}")
    from app.telegram import alert_trade_opened
    alert_trade_opened(trade)

    # ── Live execution ────────────────────────────
    if config.TRADING_MODE == 'live':
        from app.kraken_trader import place_order, btc_qty_to_contracts
        contracts   = btc_qty_to_contracts(quantity, price)
        live_result = place_order(symbol, side.lower(), contracts)
        if live_result['status'] == 'ok':
            trade['live_order_id'] = live_result['order_id']
            state['positions'][symbol] = trade
            _save_state(state, user_id)
            _log(f"  🔴 LIVE order placed — ID: {live_result['order_id']} ({contracts} contracts)")
        else:
            _log(f"  ⚠️ LIVE order FAILED: {live_result['message']} (paper trade recorded)")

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

    _log(f"CLOSED {pos['side']} {symbol} @ ${current_price:.4f} | PnL: ${pnl:.2f} ({closed['pnl_pct']}%) | {reason}")
    from app.telegram import alert_trade_closed
    alert_trade_closed(closed, state['balance'])

    # ── Live execution ────────────────────────────
    if config.TRADING_MODE == 'live':
        from app.kraken_trader import close_position
        live_result = close_position(symbol)
        if live_result['status'] == 'ok':
            _log(f"  🔴 LIVE position closed — ID: {live_result.get('order_id', '')}")
        else:
            _log(f"  ⚠️ LIVE close FAILED: {live_result['message']}")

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


def update_trailing_stop(symbol, current_price, atr=None, user_id=None):
    """
    Two-stage trailing stop (matches original plan):
      Stage 1 — profit >= 2×ATR → move SL to entry (breakeven, risk-free)
      Stage 2 — profit >= 3×ATR → trail SL at 1×ATR behind current price
    Returns updated pos dict if anything changed, else None.
    """
    if not atr or atr <= 0:
        return None
    state = _load_state(user_id)
    pos   = state['positions'].get(symbol)
    if not pos:
        return None

    entry   = pos['entry_price']
    side    = pos['side']
    updated = False

    breakeven_trigger = config.TRAILING_BREAKEVEN_MULT * atr  # 2×ATR
    trail_trigger     = config.TRAILING_START_MULT     * atr  # 3×ATR
    trail_dist        = config.TRAILING_SL_MULT        * atr  # 1×ATR

    if side == 'BUY':
        profit = current_price - entry

        # Stage 2: trail at 1×ATR behind current price
        if profit >= trail_trigger:
            pos['trail_active'] = True
            new_sl = round(current_price - trail_dist, 4)
            if new_sl > pos['stop_loss']:
                pos['stop_loss'] = new_sl
                updated = True

        # Stage 1: move to breakeven (only if not already past breakeven)
        elif profit >= breakeven_trigger:
            new_sl = round(entry, 4)
            if new_sl > pos['stop_loss']:
                pos['stop_loss'] = new_sl
                updated = True

    else:  # SHORT
        profit = entry - current_price

        # Stage 2
        if profit >= trail_trigger:
            pos['trail_active'] = True
            new_sl = round(current_price + trail_dist, 4)
            if new_sl < pos['stop_loss']:
                pos['stop_loss'] = new_sl
                updated = True

        # Stage 1
        elif profit >= breakeven_trigger:
            new_sl = round(entry, 4)
            if new_sl < pos['stop_loss']:
                pos['stop_loss'] = new_sl
                updated = True

    if updated:
        state['positions'][symbol] = pos
        _save_state(state, user_id)
    return pos if updated else None


def check_stop_loss_take_profit(symbol, current_price, user_id=None):
    state = _load_state(user_id)
    pos   = state['positions'].get(symbol)
    if not pos:
        return None

    # Time-based exit: 6h hard limit for losing trades; extend profitable trades
    try:
        entry_time = datetime.fromisoformat(pos['entry_time'])
        hours_open = (datetime.now() - entry_time).total_seconds() / 3600

        if hours_open >= config.MAX_TRADE_HOURS:
            if pos['side'] == 'BUY':
                current_pnl = (current_price - pos['entry_price']) * pos['quantity']
            else:
                current_pnl = (pos['entry_price'] - current_price) * pos['quantity']

            if current_pnl <= 0:
                # Unprofitable at 6h — close immediately
                return close_trade(symbol, current_price, reason='max_duration', user_id=user_id)

            # Profitable at 6h — extend 2 more hours (6-8h window: just let it run)
            if hours_open < config.MAX_TRADE_HOURS + 2:
                pass

            else:
                # 8h+ and still profitable: activate trailing stop, let it run until SL hit
                if not pos.get('trail_active'):
                    atr_val = pos.get('atr') or (current_price * 0.005)
                    trail_dist = atr_val * config.TRAILING_SL_MULT
                    if pos['side'] == 'BUY':
                        new_sl = round(current_price - trail_dist, 4)
                        if new_sl > pos['stop_loss']:
                            pos['stop_loss'] = new_sl
                    else:
                        new_sl = round(current_price + trail_dist, 4)
                        if new_sl < pos['stop_loss']:
                            pos['stop_loss'] = new_sl
                    pos['trail_active'] = True
                    state['positions'][symbol] = pos
                    _save_state(state, user_id)
                    sl_val = pos['stop_loss']
                    _log(f'  Extended hold → trail SL activated @ ${sl_val:.4f} ({hours_open:.1f}h open)')
    except Exception:
        pass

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


def get_version_stats(user_id=None) -> dict:
    """Return P&L breakdown by signal version (A, B, or legacy None)."""
    trades = _load_state(user_id)['trades']
    result = {}
    for t in trades:
        ver = t.get('version') or 'legacy'
        if ver not in result:
            result[ver] = {'trades': 0, 'wins': 0, 'pnl': 0.0}
        result[ver]['trades'] += 1
        pnl = t.get('pnl', 0)
        result[ver]['pnl']   = round(result[ver]['pnl'] + pnl, 2)
        if pnl > 0:
            result[ver]['wins'] += 1
    for ver in result:
        n = result[ver]['trades']
        result[ver]['win_rate'] = round(result[ver]['wins'] / n * 100, 1) if n else 0
    return result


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


