# Bot 1 — Step 1 infrastructure investigation (MEXC vs WEEX)

> **CORRECTION added 2026-09-13, after Step 2/3 (see FINDINGS_step2_shadow_quoter.md):**
> every edge/breakeven number in section 5 below ("Is there actually edge?") is computed
> from MEXC's `bookTicker` bid/ask on the quoting leg — the same thin-leg top-of-book
> later shown, via `trade_vs_top_probe.py`, to be flickering quote noise that real trades
> essentially never touch (0% of BTCUSD1/DOGEUSD1 trades landed exactly at that price).
> Read the "4–10bps of edge" claims below as **not established as real, tradeable edge** —
> they're likely the same measurement artifact that separately fooled the Bot 2
> cross-exchange investigation (see memory: `mexc-bookticker-unreliable-reference`). This
> does NOT change Bot 1's final "don't build" verdict — that verdict was reached
> independently in Step 2/3 using real trade prints as the fill criterion, not these
> numbers. Left below unedited for the historical record; treat section 5 as superseded.

Date: 13 September 2026
Environment: flinktrade-staging. Public, unauthenticated market data only — no API keys,
no production DB, no trading engine, no orders placed. `.env` here carries no broker
credentials and `TRADING_MODE` is pinned to paper.

Reproduce with the scripts in this directory: `scan_triangles.py` (pair discovery),
`edge_survey.py` (edge across many triangles), `maker_edge.py` (one triangle in detail),
`latency_decay.py` (does the edge survive the hedge delay). Protobuf stubs are generated
into `pb/` from the vendored schemas in `proto/`:

```bash
python -m grpc_tools.protoc -I proto --python_out=pb proto/*.proto
```

---

## 1. WebSocket support — confirmed on MEXC, weak on WEEX

**MEXC.** Live connection made and data decoded end to end.

- Endpoint `wss://wbs-api.mexc.com/ws`. The legacy JSON endpoint `wss://wbs.mexc.com/ws`
  still accepts connections but refuses subscriptions with
  `"Not Subscribed successfully! ... Reason： Blocked!"` — it is dead, everything must go
  through the protobuf endpoint.
- Payloads are protobuf, not JSON. Schemas are published at
  `github.com/mexcdevelop/websocket-proto` (17 `.proto` files). Compiled and used to decode
  live frames successfully.
- Aggregation at **10 ms** confirmed working:
  `spot@public.aggre.bookTicker.v3.api.pb@10ms@<symbol>`.
- Measured: **~99 book updates/sec/symbol**, three symbols on one connection, ~1,977 updates
  per symbol per 20 s.
- Push latency (exchange `sendTime` → local receipt) from this host: **p50 120 ms,
  p95 126 ms, max 249 ms**.
- Limits: 30 subscriptions per connection, connection valid ≤ 24 h, disconnect after 60 s
  without data flow.

Private fill data exists and is documented, but **could not be verified without credentials**:
- `POST/PUT/DELETE/GET /api/v3/userDataStream` (listenKey, 60 min validity, keepalive ~30 min).
- Channels `spot@private.deals.v3.api` (fills), `spot@private.orders.v3.api`,
  `spot@private.account.v3.api`.
- `PrivateDealsV3Api.proto` carries `price, quantity, amount, tradeType, isMaker,
  tradeId, clientOrderId, orderId, feeAmount, feeCurrency, time` — everything a hedge
  trigger needs.

**WEEX.** Works, but is an order of magnitude slower.

- Public WS at `wss://ws-spot.weex.com/v3/ws/public`, JSON, subscribe with
  `{"method":"SUBSCRIBE","params":["BTCUSDC@ticker"],"id":1}`.
- Measured: **incremental depth ~2.0 msg/s, ticker ~0.5 msg/s** — against MEXC's ~99/s.
- Order book REST returns only 15 levels, and the `limit` parameter errors out
  (`40015 系统异常`); only bare `type=step0` works.
- WEEX BTCUSDC and BTCUSDT both showed a **0.00 bps locked spread** with deep size, which
  looks like a mirrored/synthetic book rather than organic flow. I could not verify this
  either way without trading, and flag it as an unresolved risk.

**Conclusion: MEXC, decisively.** ~50× the market data rate, real 10 ms aggregation,
published protobuf schemas, and a documented private fill stream.

## 2. Triangulation triples — they exist, 513 of them

From `GET /api/v3/exchangeInfo` and `GET /api/v3/defaultSymbols`: 2,009 listed symbols,
**1,912 enabled for API trading**. Quote currencies: USDT (1,580), USDC (245), USD1 (123),
BTC (21), EUR (16), ETH (8), BRL (6), USDE (6), USDF (4).

**513 structural triangles** where all three legs are API-tradable. Bridge pairs are real
and liquid — USDCUSDT carries **$47 M of bids within 5 bps of mid**.

Liquidity is the filter, not structure:

| weakest leg 24 h quote volume | triangles |
|---|---|
| ≥ $10 M | 0 |
| ≥ $1 M | 2 |
| ≥ $100 k | 26 |
| ≥ $10 k | 436 |

WEEX by comparison has only 89 structural triangles (USDT/USDC/BTC quotes only).

## 3. Batch orders — endpoint exists, but **cannot** be used for triangulation

`POST /api/v3/batchOrders` is real. But:

- **Max 20 orders, all of the same symbol.** The documentation is explicit:
  "Supports 20 orders with a same symbol in a batch."
- **Not atomic.** Orders succeed and fail independently; the response mixes `orderId`
  entries with per-order `code`/`msg` errors.
- Rate limit 12 req/s, shared with cancel.

A triangular hedge spans three different symbols, so it **cannot** be placed as one batch
call, and there is no atomic multi-symbol primitive anywhere in the API. The hedge must be
two sequential single-symbol orders, each of which can independently fail. WEEX is the same
or worse (`POST /api/v3/order/batch`, max 10, same symbol only, non-atomic).

**This is a design constraint, not a blocker** — but it means partial-hedge states are
unavoidable and Bot 1 needs an explicit reconciliation path for them.

## 4. The fee schedule is not uniform, and it decides everything

Read live from `exchangeInfo`, per symbol:

| (maker, taker) | symbols |
|---|---|
| 0 % / 0.05 % | 1,615 |
| **0 % / 0 %** | **271** |
| 0.01 % / 0.01 % | 123 |

USDC and USD1 legs are largely **zero-fee on both sides**; USDT legs charge 5 bps taker.
A hedge routed through the zero-fee legs costs nothing; the same hedge routed through a
USDT leg costs 5 bps, which is more than most of the available edge.

Also caught: **ETHUSDC and SOLUSDC do not support MARKET orders** (`LIMIT` and
`LIMIT_MAKER` only). Any "flatten now" path on those legs must use a marketable limit order.
`scan_triangles.py` reports this per leg.

## 5. Is there actually edge? Measured, not assumed

For each triangle I computed the **break-even resting price** — the price at which a maker
fill can be immediately flattened through the other two legs for exactly zero — and expressed
it as bps relative to current top-of-book on the quoting leg. Positive means a quote can rest
*at* top-of-book and still be flattened at a profit. This is precisely the
"hedge immediately or don't quote" test.

### The liquid triangle barely works

BTCUSDC/BTCUSDT/USDCUSDT, 89,927 samples over 300 s, only one of four configurations viable:

| configuration | p25 | p50 | p75 | positive |
|---|---|---|---|---|
| maker BUY BTCUSDC → hedge via BTCUSDT | −6.43 | −5.94 | −5.58 | 0.0 % |
| maker SELL BTCUSDC → hedge via BTCUSDT | −3.09 | −2.82 | −2.17 | 0.0 % |
| **maker BUY BTCUSDT → hedge SELL BTCUSDC + SELL USDC** | **+0.49** | **+0.84** | **+1.33** | **91.6 %** |
| maker SELL BTCUSDT → hedge via BTCUSDC | −2.93 | −2.28 | −2.01 | 0.0 % |

The three losing configurations all route the hedge through BTCUSDT's 5 bps taker fee, which
exceeds the available edge. The winning one is zero-fee on all three legs. But it is
**one-sided** (bid only) and the hedge is capped by BTCUSDC top-of-book — p50 $751, p10 $45.
At 0.84 bps that is roughly **$0.06 of gross profit per cycle**.

### The wide-spread triangles work far better, on both sides

| triangle | config | p50 edge | positive |
|---|---|---|---|
| DOGEUSD1/DOGEUSDT/USD1USDT | maker BUY DOGEUSD1 | **+9.98 bps** | 100 % |
| DOGEUSD1/DOGEUSDT/USD1USDT | maker SELL DOGEUSD1 | **+9.25 bps** | 100 % |
| BNBUSDC/BNBUSDT/USDCUSDT | maker BUY BNBUSDC | +7.53 bps | 100 % |
| BNBUSDC/BNBUSDT/USDCUSDT | maker SELL BNBUSDC | +6.17 bps | 100 % |
| GOLD(XAUT)USD1/GOLD(XAUT)USDT/USD1USDT | maker SELL on USD1 leg | +4.65 bps | 100 % |
| BTCUSD1/BTCUSDT/USD1USDT | both sides | +4.00 bps | 100 % |
| XRPUSDC/XRPUSDT/USDCUSDT | both sides | +2.60 / +3.30 bps | 100 % |

**Both sides are simultaneously positive.** That is the configuration the redesign wants: rest
a bid and an ask on the illiquid leg, and whichever one fills can be flattened immediately at
a profit. It is available because those legs carry 20–33 bps spreads while the hedge legs are
tight.

Critically, the thin leg is the one we *quote* on — we do not need liquidity there, only a
counterparty. The legs we must *hedge into* are deep:

| hedge leg | bids within 25 bps | asks within 25 bps |
|---|---|---|
| USD1USDT | $4,415,767 | $1,631,903 |
| DOGEUSDT | $1,031,943 | $293,074 |
| XRPUSDT | $338,299 | $402,840 |
| BNBUSDT | $149,451 | $185,738 |

Hedge capacity exceeds the $1,000-notional working size by two to three orders of magnitude.

### Latency is not the binding constraint

Given an edge that is positive now, is it still positive once the hedge lands?

| delay | still > 0 | still > 0.5 bps | median edge then |
|---|---|---|---|
| 120 ms (WS only) | 99.2 % | 71.8 % | 0.81 |
| 250 ms (REST only) | 98.7 % | 71.6 % | 0.79 |
| **370 ms (realistic total)** | **98.2 %** | 71.4 % | 0.79 |
| 1000 ms | 96.2 % | 70.5 % | 0.78 |

BTCUSDT mid moves only 0.08 bps (p90) over 370 ms. The dislocation is a **persistent
structural basis, not a fleeting arb** — it survives a full second 96 % of the time. Measured
REST round trip from this host is 256 ms (p50), TLS connect 6 ms, so the fill→hedge window is
roughly 370 ms and that is comfortably inside the edge's lifetime.

---

## What this does and does not establish

Confirmed with real data:

1. MEXC has the WebSocket infrastructure, including a documented private fill stream.
2. Viable triangulation triples exist — 513 structurally, ~26 with meaningful liquidity.
3. Batch orders exist but are same-symbol only and non-atomic, so the hedge cannot be atomic.
4. Several triangles offer 4–10 bps of edge on **both** sides, immediately hedgeable into
   deep books, at zero fees.
5. Latency does not eat the edge.

**Not established, and not knowable without a funded live test:**

- **Fill rate.** Every edge number above is conditional on getting filled. On the wide-spread
  legs we would be resting quotes in books doing ~$140 k/day; fills may be rare.
- **Adverse selection.** The BTCUSDT configuration requires a maker fill at the bid behind a
  very large queue — such fills arrive precisely when the book is sweeping through, which is
  the worst moment to be filled. Persistent positive edge that nobody arbitrages is itself a
  warning sign, and the most likely explanation is that the fills are selected against.
- **Real queue position and cancel/replace latency** under MEXC's 12 req/s order limit.
- Whether WEEX's locked, deep books are genuine or mirrored.

The honest summary: the infrastructure is there and the edge is measurable and real, but
the economics per cycle are small ($0.06–$1.00 per $1,000 notional depending on triangle),
and the one number that decides viability — fill rate — cannot be measured from public data.

## Suggested next step

Before designing the bot, run a **read-only shadow quoter**: compute where the bid and ask
*would* rest given the immediate-hedge constraint, log every time the public trade tape
crosses those prices, and count simulated fills. That converts the unknown fill rate into a
measured one without placing an order or needing credentials. It is a few hours of work and
it decides whether Bot 1 is worth building at all.
