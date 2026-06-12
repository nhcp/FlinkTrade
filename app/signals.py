# ─────────────────────────────────────────────
#  signals.py  —  Signal engines
#
#  generate_signal()      old price-action engine (dashboard signal card)
#  get_combined_signal()  NEW — Version A + Version B hybrid
#
#  Rules (old engine):
#  BUY  → (Bullish breakout OR bullish candle pattern)
#          AND RSI not overbought
#          AND market not in downtrend
#          AND volume spike confirms
#
#  SELL → (Bearish breakout OR bearish candle pattern)
#          AND RSI not oversold
#          AND market not in uptrend
#          AND volume spike confirms
#
#  HOLD → Nothing lines up — stay out
# ─────────────────────────────────────────────

import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

BULLISH_PATTERNS = {"hammer", "bullish_engulfing"}
BEARISH_PATTERNS = {"shooting_star", "bearish_engulfing"}


def generate_signal(latest: dict) -> dict:
    """
    Takes the latest indicator values and returns a trading signal.
    Returns: { signal, strength, reasons }
    """
    reasons_buy  = []
    reasons_sell = []
    score_buy    = 0
    score_sell   = 0

    rsi       = latest["rsi"]
    pattern   = latest["pattern"]
    structure = latest["market_structure"]
    vol_spike = latest["vol_spike"]
    bull_bo   = latest["bullish_breakout"]
    bear_bo   = latest["bearish_breakout"]

    # ── BUY scoring ──────────────────────────
    if bull_bo:
        score_buy += 3
        reasons_buy.append("Resistance breakout with volume")

    if pattern in BULLISH_PATTERNS:
        score_buy += 2
        reasons_buy.append(f"Bullish candle pattern: {pattern.replace('_', ' ').title()}")

    if rsi < config.RSI_OVERSOLD:
        score_buy += 1
        reasons_buy.append(f"RSI oversold ({rsi:.1f})")

    if structure == "uptrend":
        score_buy += 1
        reasons_buy.append("Market structure: uptrend")

    if vol_spike:
        score_buy += 1
        reasons_buy.append("Volume spike confirms move")

    # ── SELL scoring ─────────────────────────
    if bear_bo:
        score_sell += 3
        reasons_sell.append("Support breakdown with volume")

    if pattern in BEARISH_PATTERNS:
        score_sell += 2
        reasons_sell.append(f"Bearish candle pattern: {pattern.replace('_', ' ').title()}")

    if rsi > config.RSI_OVERBOUGHT:
        score_sell += 1
        reasons_sell.append(f"RSI overbought ({rsi:.1f})")

    if structure == "downtrend":
        score_sell += 1
        reasons_sell.append("Market structure: downtrend")

    if vol_spike:
        score_sell += 1
        reasons_sell.append("Volume spike confirms move")

    # ── Decision ─────────────────────────────
    # Require at least score 3 to act (breakout alone is enough, pattern needs backup)
    if score_buy >= 3 and score_buy > score_sell:
        signal   = "BUY"
        strength = "Strong" if score_buy >= 5 else "Moderate"
        reasons  = reasons_buy

    elif score_sell >= 3 and score_sell > score_buy:
        signal   = "SELL"
        strength = "Strong" if score_sell >= 5 else "Moderate"
        reasons  = reasons_sell

    else:
        signal   = "HOLD"
        strength = "—"
        reasons  = ["No clear signal — waiting for better setup"]

    return {
        "signal":    signal,
        "strength":  strength,
        "reasons":   reasons,
        "score_buy": score_buy,
        "score_sell":score_sell,
        "rsi":       round(rsi, 2),
        "pattern":   pattern,
        "structure": structure,
        "price":     latest["current_price"],
        "support":   latest["nearest_support"],
        "resistance":latest["nearest_resistance"],
    }


# ── Version A + Version B hybrid ─────────────────────────────────────────────
#
#  Imported lazily to avoid circular imports at module load time.

def _version_a(ml: dict, rules: dict) -> dict:
    """
    ML first, Rules confirm.
    ML must predict BUY/SELL with >= 62% confidence (S1/S2 threshold).
    Rules must output the SAME direction.
    """
    _VERSION_A_THRESHOLD = 0.62
    # ML must be confident and directional
    if ml.get("error"):
        return {"signal": "HOLD", "reason": f"ML error: {ml['error']}"}
    if ml["raw_signal"] == "HOLD":
        return {"signal": "HOLD", "reason": "ML predicts HOLD"}
    if ml["confidence"] < _VERSION_A_THRESHOLD:
        return {"signal": "HOLD", "reason": f"ML confidence {ml['confidence']:.0%} < {_VERSION_A_THRESHOLD:.0%}"}

    ml_dir = ml["raw_signal"]   # "BUY" or "SELL"

    # Rules must agree — same direction, no block
    if rules.get("error"):
        return {"signal": "HOLD", "reason": f"Rules error: {rules['error']}"}
    if rules.get("blocked_reason"):
        return {"signal": "HOLD", "reason": f"Rules blocked: {rules['blocked_reason']}"}
    if rules["signal"] != ml_dir:
        return {"signal": "HOLD",
                "reason": f"ML says {ml_dir} but Rules say {rules['signal']}"}

    return {
        "signal": ml_dir,
        "reason": f"ML {ml['confidence']:.0%} conf + Rules confirm {ml_dir}",
    }


def _version_b(rules: dict, ml: dict, symbol: str = None) -> dict:
    """
    Rules first, ML confirms.
    Rules must output BUY/SELL (all 3 layers aligned).
    ML must have P(same direction) >= ML_CONFIRM_THRESHOLD (55%).
    4H EMA20 trend filter rejects counter-trend trades.
    """
    # Rules must be directional and unblocked
    if rules.get("error"):
        return {"signal": "HOLD", "reason": f"Rules error: {rules['error']}"}
    if rules.get("blocked_reason"):
        return {"signal": "HOLD", "reason": f"Rules blocked: {rules['blocked_reason']}"}
    if rules["signal"] == "HOLD":
        return {"signal": "HOLD", "reason": "Rules say HOLD (layers not aligned)"}

    rules_dir = rules["signal"]   # "BUY" or "SELL"

    # 4H trend filter — reject trades that go against the higher-timeframe trend
    if symbol:
        try:
            from app.fetcher import get_candles as _get_candles
            import pandas_ta as _ta
            df4h = _get_candles(symbol, "4h", 30)
            if df4h is not None and len(df4h) >= 20:
                df4h["ema20"] = _ta.ema(df4h["close"], length=20)
                last4h = df4h.iloc[-1]
                close4h = float(last4h["close"])
                ema20   = float(last4h["ema20"]) if not __import__("pandas").isna(last4h["ema20"]) else None
                if ema20 is not None:
                    if rules_dir == "BUY"  and close4h < ema20:
                        return {"signal": "HOLD", "reason": "4H trend bearish (close < EMA20) — no long"}
                    if rules_dir == "SELL" and close4h > ema20:
                        return {"signal": "HOLD", "reason": "4H trend bullish (close > EMA20) — no short"}
        except Exception:
            pass   # if 4H data unavailable, skip filter rather than block the signal

    # ML must lean the same way
    if ml.get("error"):
        return {"signal": "HOLD", "reason": f"ML error: {ml['error']}"}

    probs    = ml.get("probabilities", {})
    ml_prob  = probs.get(rules_dir, 0.0)
    threshold = config.ML_CONFIRM_THRESHOLD

    if ml_prob < threshold:
        return {"signal": "HOLD",
                "reason": f"Rules say {rules_dir} but ML P({rules_dir})={ml_prob:.0%} < {threshold:.0%}"}

    return {
        "signal": rules_dir,
        "reason": f"Rules signal {rules_dir}, ML confirms P={ml_prob:.0%}",
    }


def get_combined_signal(symbol: str = None) -> dict:
    """
    Run Version A and Version B simultaneously.
    Version A: ML first → Rules confirm  (priority)
    Version B: Rules first → ML confirm

    Returns:
      signal    "BUY" | "SELL" | "HOLD"
      version   "A" | "B" | None
      reason    str — why this signal was chosen
      version_a dict — Version A internals
      version_b dict — Version B internals
      ml        dict — raw ML result
      rules     dict — raw rules result
    """
    from app.ml_model    import get_signal as _ml
    from app.rules_engine import get_signal as _rules

    symbol = symbol or config.DEFAULT_COIN

    ml    = _ml(symbol)
    rules = _rules(symbol)

    # Version A is BTC-only (ML was trained on BTC data)
    if symbol == 'PI_XBTUSD':
        ver_a = _version_a(ml, rules)
    else:
        ver_a = {'signal': 'HOLD', 'reason': 'Version A is BTC-only'}

    ver_b = _version_b(rules, ml, symbol=symbol)

    # Version A has priority; if both fire with same direction, A wins
    if ver_a["signal"] != "HOLD":
        return {
            "signal":    ver_a["signal"],
            "version":   "A",
            "reason":    ver_a["reason"],
            "version_a": ver_a,
            "version_b": ver_b,
            "ml":        ml,
            "rules":     rules,
        }

    if ver_b["signal"] != "HOLD":
        return {
            "signal":    ver_b["signal"],
            "version":   "B",
            "reason":    ver_b["reason"],
            "version_a": ver_a,
            "version_b": ver_b,
            "ml":        ml,
            "rules":     rules,
        }

    return {
        "signal":    "HOLD",
        "version":   None,
        "reason":    f"A: {ver_a['reason']} | B: {ver_b['reason']}",
        "version_a": ver_a,
        "version_b": ver_b,
        "ml":        ml,
        "rules":     rules,
    }
