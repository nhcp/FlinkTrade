"""
Three pre-registered stress tests for the funding-carry pilot.

(a) Funding sign-flip persistence — real historical stretches of sustained
    negative funding, plus a synthetic worst-case flip.
(b) Frozen/no-rebalance window during a historical crash — 24h and 48h,
    can't exit or top up margin, both directions of move checked.
(c) Liquidation-cascade survival — named historical episodes plus a full-
    history scan for the actual adverse direction for THIS position
    (short perp / long spot loses on a sharp price RISE, not a crash).

Run standalone: `python3 stress.py`
"""

import pandas as pd

from engine import _merged, TARGET_NOTIONAL, LEVERAGE, MAINT_MARGIN_RATE

NAMED_EPISODES = {
    "2020-03-12/13 COVID crash":  ("2020-03-11", "2020-03-14"),
    "2022-05 Terra/Luna collapse": ("2022-05-07", "2022-05-13"),
    "2022-11 FTX collapse":        ("2022-11-06", "2022-11-11"),
}


# ---------------------------------------------------------------------------
# (a) Funding sign-flip persistence
# ---------------------------------------------------------------------------

def funding_sign_flip(symbol: str, target_notional: float = TARGET_NOTIONAL) -> dict:
    df = _merged(symbol)[["time", "funding_rate"]].copy()
    df["negative"] = df["funding_rate"] < 0

    # longest and deepest real negative-funding streaks (short leg pays during these)
    streak_id = (df["negative"] != df["negative"].shift()).cumsum()
    streaks = (df[df["negative"]].groupby(streak_id[df["negative"]])
               .agg(start=("time", "first"), end=("time", "last"),
                    bars=("funding_rate", "size"), sum_rate=("funding_rate", "sum")))
    streaks["days"] = (streaks["end"] - streaks["start"]).dt.total_seconds() / 86400
    streaks["drag_usd"] = streaks["sum_rate"] * target_notional  # short pays when rate<0, so this is negative $
    worst_longest = streaks.sort_values("days", ascending=False).head(3)
    worst_deepest = streaks.sort_values("drag_usd").head(3)

    # synthetic worst case: sign flips and stays flipped at the historical 1st-percentile
    # (most negative) 8h rate, sustained for 14 days (42 bars)
    p1 = df["funding_rate"].quantile(0.01)
    synthetic_drag_usd = p1 * target_notional * 42

    return dict(
        symbol=symbol, n_bars=len(df), pct_negative=df["negative"].mean() * 100,
        worst_longest=worst_longest, worst_deepest=worst_deepest,
        p1_rate=p1, synthetic_14d_drag_usd=synthetic_drag_usd,
    )


# ---------------------------------------------------------------------------
# (b)/(c) crash-window and cascade checks
# ---------------------------------------------------------------------------

def _worst_moves_in_window(df: pd.DataFrame, start: str, end: str) -> dict:
    sub = df[(df["time"] >= pd.Timestamp(start, tz="UTC")) & (df["time"] <= pd.Timestamp(end, tz="UTC"))]
    if sub.empty:
        return None
    ref = sub["mark_close"].iloc[0]
    max_up = (sub["mark_high"].max() - ref) / ref * 100
    max_down = (ref - sub["mark_low"].min()) / ref * 100
    return dict(ref_price=ref, max_up_pct=max_up, max_down_pct=max_down,
                mark_high=sub["mark_high"].max(), mark_low=sub["mark_low"].min())


def named_episode_check(symbol: str, leverage: float = LEVERAGE,
                         maint_margin_rate: float = MAINT_MARGIN_RATE,
                         target_notional: float = TARGET_NOTIONAL) -> list:
    df = _merged(symbol)
    out = []
    for name, (start, end) in NAMED_EPISODES.items():
        m = _worst_moves_in_window(df, start, end)
        if m is None:
            out.append(dict(episode=name, symbol=symbol, available=False))
            continue
        # perp-leg-only, non-cross-margined margin ratio after the worst up-move in the window
        qty = target_notional / m["ref_price"]
        margin0 = target_notional / leverage
        loss_on_up = qty * (m["mark_high"] - m["ref_price"])
        margin_after_up = margin0 - loss_on_up
        ratio_after_up = margin_after_up / (qty * m["mark_high"])
        out.append(dict(
            episode=name, symbol=symbol, available=True,
            max_up_pct=m["max_up_pct"], max_down_pct=m["max_down_pct"],
            margin0=margin0, loss_on_up_usd=loss_on_up,
            margin_ratio_after_up=ratio_after_up,
            would_liquidate=ratio_after_up < maint_margin_rate,
        ))
    return out


def worst_adverse_move_scan(symbol: str, hours: int) -> dict:
    """Full-history scan for the largest `hours`-window mark-price INCREASE
    (the adverse direction for a short-perp leg) — not assumed from named dates."""
    df = _merged(symbol)[["time", "mark_close", "mark_high"]].copy()
    df = df.set_index("time")
    bars = max(1, hours // 8)
    roll_ref = df["mark_close"].shift(bars)
    up_move_pct = (df["mark_high"].rolling(bars).max() - roll_ref) / roll_ref * 100
    idx = up_move_pct.idxmax()
    return dict(symbol=symbol, window_hours=hours, worst_up_pct=up_move_pct.max(),
                window_end=idx, window_start=idx - pd.Timedelta(hours=hours))


def margin_survival_check(symbol: str, worst_up_pct: float, leverage: float = LEVERAGE,
                           maint_margin_rate: float = MAINT_MARGIN_RATE) -> dict:
    """Given an isolated single-window adverse move (no funding offset, frozen/can't react),
    what leverage survives it on the perp leg alone?"""
    margin_ratio_frac = 1 / leverage
    loss_frac = worst_up_pct / 100
    remaining_ratio = (margin_ratio_frac - loss_frac) / (1 + loss_frac)
    return dict(worst_up_pct=worst_up_pct, leverage=leverage,
                remaining_margin_ratio=remaining_ratio,
                would_liquidate=remaining_ratio < maint_margin_rate)


if __name__ == "__main__":
    for sym in ("BTCUSDT", "ETHUSDT"):
        print(f"\n{'=' * 70}\n{sym} — (a) funding sign-flip\n{'=' * 70}")
        r = funding_sign_flip(sym)
        print(f"bars: {r['n_bars']}  pct negative: {r['pct_negative']:.1f}%")
        print("worst (longest) negative streaks:\n", r["worst_longest"][["start", "end", "days", "drag_usd"]])
        print("worst (deepest $ drag) negative streaks:\n", r["worst_deepest"][["start", "end", "days", "drag_usd"]])
        print(f"1st-percentile 8h rate: {r['p1_rate']*100:.4f}%  "
              f"synthetic 14d sustained-flip drag: ${r['synthetic_14d_drag_usd']:+.2f}")

        print(f"\n{sym} — (b) named-episode window check (both directions, mark price)")
        for ep in named_episode_check(sym):
            if not ep["available"]:
                print(f"  {ep['episode']}: no mark-price data available")
                continue
            print(f"  {ep['episode']}: up {ep['max_up_pct']:+.1f}% / down -{ep['max_down_pct']:.1f}% "
                  f"| perp-leg-only margin ratio after up-move: {ep['margin_ratio_after_up']:.3f} "
                  f"(liquidate: {ep['would_liquidate']})")

        print(f"\n{sym} — (c) full-history worst adverse (UP) move scan")
        for h in (24, 48):
            w = worst_adverse_move_scan(sym, h)
            print(f"  worst {h}h up-move: {w['worst_up_pct']:.1f}%  "
                  f"window: {w['window_start']} .. {w['window_end']}")
            for lev in (1.0, 2.0, 3.0):
                s = margin_survival_check(sym, w["worst_up_pct"], leverage=lev)
                print(f"    leverage={lev}x -> remaining margin ratio {s['remaining_margin_ratio']:.3f} "
                      f"(liquidate: {s['would_liquidate']})")
