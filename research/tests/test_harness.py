"""Unit tests for research/harness.py."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

import pandas as pd

RESEARCH_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RESEARCH_DIR))

from harness import compute_metrics, simulate_lots  # noqa: E402

GATES_DIR = RESEARCH_DIR / "gates"


class TestGitPreRegistrationCheck(unittest.TestCase):
    """Harness must refuse to run gate/strategy files that are not committed."""

    def test_uncommitted_gate_exits_with_error(self):
        gate_data = {
            "strategy": "trend_200sma",
            "symbols": ["BTCUSDT"],
            "timeframe": "1d",
            "data_range": "1y",
            "cost_per_side": 0.001,
            "pass_mode": "any_symbol",
            "conditions": [
                {"metric": "total_return", "operator": ">", "threshold": 0}
            ],
        }
        temp_gate = GATES_DIR / "_test_uncommitted_gate.json"
        try:
            with open(temp_gate, "w") as fh:
                json.dump(gate_data, fh)
            result = subprocess.run(
                [sys.executable, str(RESEARCH_DIR / "harness.py"), "_test_uncommitted_gate"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("not committed", result.stderr)
        finally:
            if temp_gate.exists():
                temp_gate.unlink()


class TestLookaheadShift(unittest.TestCase):
    """Position shift(1) must prevent a strategy from profiting on the current bar."""

    def _make_alternating_df(self, n: int = 400) -> pd.DataFrame:
        """Daily OHLCV where returns alternate strictly: -1%, +1%, -1%, +1% ..."""
        prices = [1.0]
        for i in range(1, n):
            prices.append(prices[-1] * (0.99 if i % 2 == 1 else 1.01))
        dates = pd.date_range("2020-01-01", periods=n, freq="D", tz="UTC")
        return pd.DataFrame(
            {"open": prices, "high": prices, "low": prices, "close": prices, "volume": 1.0},
            index=dates,
        )

    def test_perfect_predictor_cannot_exploit_current_bar(self):
        """
        Strategy reads bar t's return direction and sets position = 1 when positive.
        Without the harness shift this would be a perfect predictor (uses the bar's
        own return to decide position, then earns that return).

        After shift(1): the position computed from bar t's return is applied to bar
        t+1.  On alternating data (-1/+1/-1/...) the strategy is always one step
        out of phase — it bets long after a +1% bar, but the next bar is always -1%.
        Total return must be negative.
        """
        df = self._make_alternating_df()

        def perfect_predictor(df):
            r = df["close"].pct_change().fillna(0)
            return (r > 0).astype(int)

        m = compute_metrics(df, perfect_predictor, 0.0, "1d")
        self.assertLess(
            m["total_return"],
            0,
            "Lookahead predictor should lose money after the harness applies shift(1)",
        )


class TestCostPerSwitch(unittest.TestCase):
    """Transaction cost must be deducted exactly once each time position changes."""

    def test_cost_charged_exactly_once_per_switch(self):
        """
        With flat prices (bar returns = 0), all P&L comes from transaction costs.
        raw_pos = [0, 1, 1, 0, 0] produces 2 switches after shift:
          switch 1: flat → long  (bar 2)
          switch 2: long → flat  (bar 4)
        Expected total return = ((1 - cost_per_side)^2 - 1) * 100.
        Any other cost count (0 or 4) would produce a different result.
        """
        cost = 0.01
        n = 5
        dates = pd.date_range("2020-01-01", periods=n, freq="D", tz="UTC")
        prices = pd.Series(1.0, index=dates)
        df = pd.DataFrame(
            {"open": prices, "high": prices, "low": prices, "close": prices, "volume": 1.0},
            index=dates,
        )
        pos_seq = pd.Series([0.0, 1.0, 1.0, 0.0, 0.0], index=df.index)

        def fixed_positions(_df):
            return pos_seq

        m = compute_metrics(df, fixed_positions, cost, "1d")
        self.assertEqual(m["num_trades"], 2)
        expected_total_return = ((1.0 - cost) ** 2 - 1.0) * 100.0
        self.assertAlmostEqual(m["total_return"], expected_total_return, places=6)


class TestLotsMode(unittest.TestCase):
    """Lots-mode simulation: entry timing, exit condition, per-lot cost deduction."""

    def _gate(self, cost=0.0045, cadence=1):
        return {
            "cost_per_side":                   cost,
            "lot_notional":                    500.0,
            "entry_cadence_bars":              cadence,
            "entry_cadence_resets_after_exit": True,
            "timeframe":                       "1h",
        }

    def _df(self, prices):
        dates = pd.date_range("2020-01-01", periods=len(prices), freq="h", tz="UTC")
        return pd.DataFrame(
            {"open": prices, "high": prices, "low": prices, "close": prices, "volume": 1.0},
            index=dates,
        )

    def test_single_lot_profit_exit_and_cost(self):
        """
        4 bars, prices = [100, 100, 102, 102].
        One lot entered at bar 0 (close=100), cost_per_side=0.0045.
        Exit at bar 2 when pnl_pct = (102-100)/100 = 0.02 >= 0.02.

        Bar 0: no prior lots → unrealized=0; entry_cost=cost  → sr[0] = -cost
        Bar 1: 1 lot; bar_r=0; no exit; no entry              → sr[1] = 0
        Bar 2: 1 lot; bar_r=0.02; exit fires; exit_cost=cost  → sr[2] = 0.02-cost
        Bar 3: no lots; no entry                               → sr[3] = 0

        Expected total_return = (1-cost)*(1+0.02-cost)-1
        Expected: 1 closed lot, win (net_pnl = 0.02-2*cost > 0), win_rate=1.0
        """
        cost = 0.0045
        prices = [100.0, 100.0, 102.0, 102.0]
        df = self._df(prices)
        entry_sig = pd.Series([1, 0, 0, 0], index=df.index, dtype=int)

        class _Strat:
            @staticmethod
            def entries(_df):
                return entry_sig

            @staticmethod
            def exit_all(lots, price):
                total_inv = sum(l["notional"] for l in lots)
                total_unr = sum(
                    (price - l["entry_price"]) / l["entry_price"] * l["notional"]
                    for l in lots
                )
                return total_unr / total_inv >= 0.02

        sr, closed_lots, _ = simulate_lots(df, _Strat, self._gate(cost=cost))

        self.assertEqual(len(closed_lots), 1, "exactly 1 closed lot")
        self.assertTrue(closed_lots[0], "lot should be a win")

        strat_eq = (1.0 + sr).cumprod()
        actual   = (strat_eq.iloc[-1] - 1.0) * 100.0
        expected = ((1.0 - cost) * (1.0 + 0.02 - cost) - 1.0) * 100.0
        self.assertAlmostEqual(
            actual, expected, places=6,
            msg="total return must match hand-computed 2×cost_per_side round-trip deduction",
        )

    def test_multi_lot_portfolio_loss_exit(self):
        """
        5 bars, prices = [100, 100, 100, 97, 97].
        Cadence 2: lots open at bars 0 and 2 (both at 100).
        Loss exit fires at bar 3 when pnl_pct = (97-100)/100 = -3% <= -1.5%.
        Both lots close as losses; cadence resets after exit.
        """
        cost = 0.001
        prices = [100.0, 100.0, 100.0, 97.0, 97.0]
        df = self._df(prices)
        entry_sig = pd.Series([1, 0, 1, 0, 0], index=df.index, dtype=int)

        class _Strat:
            @staticmethod
            def entries(_df):
                return entry_sig

            @staticmethod
            def exit_all(lots, price):
                total_inv = sum(l["notional"] for l in lots)
                total_unr = sum(
                    (price - l["entry_price"]) / l["entry_price"] * l["notional"]
                    for l in lots
                )
                return total_unr / total_inv <= -0.015

        sr, closed_lots, _ = simulate_lots(df, _Strat, self._gate(cost=cost, cadence=2))

        self.assertEqual(len(closed_lots), 2, "both lots should close at bar 3")
        self.assertFalse(any(closed_lots), "both lots should be losses")


if __name__ == "__main__":
    unittest.main()
