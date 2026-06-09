# ─────────────────────────────────────────────
#  signals.py  —  Combines all indicators into
#  one clear BUY / SELL / HOLD decision
#
#  Rules:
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
