"""
Delta-neutral funding-carry backtest engine.

Position: continuously held long spot / short perp, unit-hedged (same BTC
or ETH quantity on both legs), no directional timing — the position opens
once at the start of the available history and stays open throughout,
exactly matching the pilot's "no signal-based entry timing, hold and
collect funding" hypothesis. Direction is fixed at long-spot/short-perp
(the only side classic cash-and-carry can run without a spot margin
borrow); see docs/research-pipeline.md pre-registration section for why
the reverse side is disclosed as out of scope rather than silently tested.

Costs modelled:
  - entry fee (spot + perp, taker)
  - fee on every rebalance trade (both legs), triggered when either leg's
    dollar notional drifts more than `rebalance_threshold` from target
  - exit fee (spot + perp, taker) at the end of the window

Funding is applied at each real historical 8h funding timestamp against
the qty actually held at that timestamp (not a summed/annualized rate).

Margin/liquidation tracking (perp leg only): the perp leg's margin wallet
is modelled as NOT cross-collateralized with the spot wallet — a
conservative, explicitly disclosed assumption (see pre-registration doc)
matching the common real-world case where spot holdings and a futures
margin account are not the same collateral pool. margin_balance tracks
initial margin + cumulative perp price P&L + cumulative funding P&L only.
Liquidation is flagged when margin_balance / current_notional falls below
`maint_margin_rate`.
"""

from dataclasses import dataclass

import pandas as pd

from data import fetch_all

# --- cost assumptions (all round-trip-per-side, i.e. charged once per fill) ---
SPOT_TAKER = 0.0025   # 0.25% — Kraken spot published retail taker
SPOT_MAKER = 0.0016   # 0.16% — Kraken spot published retail maker (informational only)
PERP_TAKER = 0.00145  # matches CLAUDE.md / harness.py repo-wide convention (0.075% fee + 0.05% slip + 0.02% spread)
PERP_MAKER = 0.0006   # matches harness.py repo-wide convention

TARGET_NOTIONAL = 4000.0     # midpoint of the $3k-5k pilot cap, per leg
REBALANCE_THRESHOLD = 0.15   # trigger rebalance when a leg's notional drifts >15% from target
LEVERAGE = 3.0                # perp leg initial margin = notional / LEVERAGE
MAINT_MARGIN_RATE = 0.005     # 0.5% of notional — conservative major-pair maintenance margin assumption


@dataclass
class CarryResult:
    symbol: str
    bars: pd.DataFrame
    n_rebalances: int
    total_cost_usd: float
    total_funding_usd: float
    total_basis_usd: float
    net_pnl_usd: float
    years: float
    capital_deployed_usd: float
    annualized_yield_pct: float
    min_margin_ratio: float
    liquidated: bool
    liquidation_time: pd.Timestamp | None


def _merged(symbol: str) -> pd.DataFrame:
    d = fetch_all(symbol)
    funding = d["funding"].rename(columns={"funding_time": "time"})
    perp = d["perp"].rename(columns={"open_time": "time", "close": "perp_close",
                                      "high": "perp_high", "low": "perp_low"})[
        ["time", "perp_close", "perp_high", "perp_low"]]
    spot = d["spot"].rename(columns={"open_time": "time", "close": "spot_close"})[["time", "spot_close"]]
    mark = d["mark"].rename(columns={"open_time": "time", "close": "mark_close",
                                      "high": "mark_high", "low": "mark_low"})[
        ["time", "mark_close", "mark_high", "mark_low"]]
    df = funding.merge(perp, on="time", how="inner").merge(spot, on="time", how="inner")
    df = df.merge(mark, on="time", how="left")
    # mark-price history starts later (2019-12-23) than funding/perp (2019-09-10) for BTC;
    # fall back to last-traded perp price for that short early window, disclosed in
    # docs/research-pipeline.md pre-registration section rather than silently patched.
    df["mark_close"] = df["mark_close"].fillna(df["perp_close"])
    df["mark_high"] = df["mark_high"].fillna(df["perp_high"])
    df["mark_low"] = df["mark_low"].fillna(df["perp_low"])
    df = df.sort_values("time").reset_index(drop=True)
    return df


def run_carry(symbol: str, target_notional: float = TARGET_NOTIONAL,
              rebalance_threshold: float = REBALANCE_THRESHOLD,
              leverage: float = LEVERAGE,
              spot_fee: float = SPOT_TAKER, perp_fee: float = PERP_TAKER,
              maint_margin_rate: float = MAINT_MARGIN_RATE,
              cross_margin: bool = False,
              start=None, end=None) -> CarryResult:
    """cross_margin=False (default, gating): perp margin wallet is separate collateral
    from the spot wallet — the realistic case unless the venue offers unified/portfolio
    margin across spot holdings and futures shorts. cross_margin=True is the optimistic
    bound: spot leg P&L is also available to backstop the perp margin in real time."""
    df = _merged(symbol)
    if start is not None:
        df = df[df["time"] >= pd.Timestamp(start, tz="UTC")]
    if end is not None:
        df = df[df["time"] <= pd.Timestamp(end, tz="UTC")]
    df = df.reset_index(drop=True)
    if df.empty:
        raise ValueError(f"no overlapping data for {symbol} in requested window")

    spot0, perp0 = df.loc[0, "spot_close"], df.loc[0, "perp_close"]
    qty = target_notional / spot0  # unit-hedged: same qty on both legs

    entry_cost = target_notional * spot_fee + qty * perp0 * perp_fee
    margin_balance = target_notional / leverage - entry_cost  # costs paid out of margin wallet at entry

    cum_funding = 0.0
    cum_basis = 0.0
    cum_cost = entry_cost
    n_rebalances = 0
    min_margin_ratio = 1.0
    liquidated = False
    liq_time = None

    mark0 = df.loc[0, "mark_close"]
    rows = []
    prev_spot, prev_perp, prev_mark = spot0, perp0, mark0
    for i in range(len(df)):
        t = df.loc[i, "time"]
        spot_px = df.loc[i, "spot_close"]
        perp_px = df.loc[i, "perp_close"]
        mark_px = df.loc[i, "mark_close"]
        mark_hi = df.loc[i, "mark_high"]
        rate = df.loc[i, "funding_rate"]

        if i > 0:
            # basis P&L (economic, both legs): long spot qty, short perp qty, last-traded prices
            basis_pnl = qty * (spot_px - prev_spot) - qty * (perp_px - prev_perp)
            cum_basis += basis_pnl
            # perp margin wallet marks to MARK price, same as a real exchange's margin engine —
            # not the same series as the basis P&L above (last-traded), by design.
            margin_balance += -qty * (mark_px - prev_mark)
            if cross_margin:
                margin_balance += qty * (spot_px - prev_spot)

        # funding: short receives when rate > 0 (paid against last-traded perp notional)
        funding_pnl = qty * perp_px * rate
        cum_funding += funding_pnl
        margin_balance += funding_pnl

        # intrabar worst case for margin ratio, using MARK price high (not last-traded) —
        # real liquidation engines trigger off mark price specifically to damp single-book
        # wicks; see docs/research-pipeline.md for the 2020-08-02 case that motivated this.
        worst_notional = qty * mark_hi
        worst_margin = margin_balance - qty * (mark_hi - mark_px)
        if cross_margin:
            # approximate simultaneous spot move as proportional to the mark move — spot and
            # mark tracked within ~0.3% of each other on the 2020-08-02 check (see pre-reg doc)
            spot_at_wick = spot_px * (mark_hi / mark_px) if mark_px else spot_px
            worst_margin += qty * (spot_at_wick - spot_px)
        worst_ratio = worst_margin / worst_notional if worst_notional > 0 else 1.0
        min_margin_ratio = min(min_margin_ratio, worst_ratio)
        if worst_ratio < maint_margin_rate and not liquidated:
            liquidated = True
            liq_time = t

        # rebalance check (post-funding, using this bar's close)
        spot_notional = qty * spot_px
        perp_notional = qty * perp_px
        rebalanced = False
        drift = max(abs(spot_notional / target_notional - 1), abs(perp_notional / target_notional - 1))
        if drift > rebalance_threshold:
            new_qty = target_notional / spot_px
            d_qty = abs(new_qty - qty)
            trade_cost = d_qty * spot_px * spot_fee + d_qty * perp_px * perp_fee
            cum_cost += trade_cost
            margin_balance -= trade_cost
            qty = new_qty
            n_rebalances += 1
            rebalanced = True

        rows.append(dict(time=t, spot_close=spot_px, perp_close=perp_px, funding_rate=rate,
                          qty=qty, notional=qty * perp_px, margin_balance=margin_balance,
                          margin_ratio=worst_ratio, cum_funding=cum_funding, cum_basis=cum_basis,
                          cum_cost=cum_cost, rebalanced=rebalanced))
        prev_spot, prev_perp, prev_mark = spot_px, perp_px, mark_px

    # exit costs
    exit_cost = qty * spot_px * spot_fee + qty * perp_px * perp_fee
    cum_cost += exit_cost

    net_pnl = cum_funding + cum_basis - cum_cost
    years = (df["time"].iloc[-1] - df["time"].iloc[0]).total_seconds() / (365.25 * 86400)
    capital_deployed = target_notional + target_notional / leverage  # spot paid in full + perp initial margin
    annualized_yield = (net_pnl / capital_deployed) / years * 100 if years > 0 else float("nan")

    bars = pd.DataFrame(rows)
    return CarryResult(
        symbol=symbol, bars=bars, n_rebalances=n_rebalances,
        total_cost_usd=cum_cost, total_funding_usd=cum_funding, total_basis_usd=cum_basis,
        net_pnl_usd=net_pnl, years=years, capital_deployed_usd=capital_deployed,
        annualized_yield_pct=annualized_yield, min_margin_ratio=min_margin_ratio,
        liquidated=liquidated, liquidation_time=liq_time,
    )


def half_split_pnl(res: CarryResult) -> tuple:
    """Net PnL (funding+basis-cost) for first half / second half of the bar series, by bar count."""
    b = res.bars
    mid = len(b) // 2
    fund_delta = b["cum_funding"].diff().fillna(b["cum_funding"].iloc[0])
    basis_delta = b["cum_basis"].diff().fillna(b["cum_basis"].iloc[0])
    cost_delta = b["cum_cost"].diff().fillna(b["cum_cost"].iloc[0])
    net_delta = fund_delta + basis_delta - cost_delta
    h1 = net_delta.iloc[:mid].sum()
    h2 = net_delta.iloc[mid:].sum()
    return h1, h2


if __name__ == "__main__":
    for sym in ("BTCUSDT", "ETHUSDT"):
        res = run_carry(sym)
        h1, h2 = half_split_pnl(res)
        print(f"\n=== {sym} — {res.years:.2f}y, {len(res.bars)} funding bars ===")
        print(f"funding: ${res.total_funding_usd:+.2f}  basis: ${res.total_basis_usd:+.2f}  "
              f"cost: ${res.total_cost_usd:.2f}  rebalances: {res.n_rebalances}")
        print(f"net PnL: ${res.net_pnl_usd:+.2f}  capital deployed: ${res.capital_deployed_usd:.2f}  "
              f"annualized yield: {res.annualized_yield_pct:+.2f}%")
        print(f"h1 net: ${h1:+.2f}  h2 net: ${h2:+.2f}")
        print(f"min margin ratio observed: {res.min_margin_ratio:.4f}  "
              f"liquidated: {res.liquidated}" + (f" at {res.liquidation_time}" if res.liquidated else ""))
