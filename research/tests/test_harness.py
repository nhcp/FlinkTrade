"""Unit tests for research/harness.py."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

import pandas as pd

RESEARCH_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RESEARCH_DIR))

from harness import compute_metrics  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()
