"""
100 pre-registered variants for the DCA bidirectional screen -- 20 per family,
fixed parameters chosen by a deterministic stratified stride sample across each
family module's PARAM_GRID (see research/dca_bidirectional_screen/families/generate_variants.py
for the exact sampling code). No parameter here is fit or selected by backtest
performance -- these are picked before any of them has been run, same discipline
as research/dca_harness/variants.py. Do not edit a variant's params after
run_screen.py has been run once; re-propose as a new, differently-named variant.
"""
import sys
from dataclasses import dataclass, field
from pathlib import Path

FAMILIES_DIR = Path(__file__).resolve().parent / "families"
sys.path.insert(0, str(FAMILIES_DIR))

import trend_regime  # noqa: E402
import atr_volatility  # noqa: E402
import momentum_exhaustion  # noqa: E402
import volume_orderflow  # noqa: E402
import ml_classifier  # noqa: E402


@dataclass
class Variant:
    name: str
    family: str          # family module filename (research/dca_bidirectional_screen/families/<family>.py)
    direction_rule: str  # explicit direction-selection rule, copied from the family module
    params: dict = field(default_factory=dict)


# --- trend_regime (Long only when close>EMA(regime_period) AND fast EMA crosses...) ---
TREND_REGIME_VARIANTS = [
    Variant(name='TR01', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=9, regime_period=100, sl_mult=1.5, slow_period=21, time_exit_bars=72, tp_mult=3.0)),
    Variant(name='TR02', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=9, regime_period=100, sl_mult=2.0, slow_period=26, time_exit_bars=72, tp_mult=3.0)),
    Variant(name='TR03', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=9, regime_period=100, sl_mult=3.0, slow_period=50, time_exit_bars=72, tp_mult=3.0)),
    Variant(name='TR04', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=9, regime_period=150, sl_mult=2.0, slow_period=21, time_exit_bars=72, tp_mult=3.0)),
    Variant(name='TR05', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=9, regime_period=150, sl_mult=3.0, slow_period=26, time_exit_bars=72, tp_mult=4.0)),
    Variant(name='TR06', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=9, regime_period=200, sl_mult=1.5, slow_period=50, time_exit_bars=72, tp_mult=4.0)),
    Variant(name='TR07', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=9, regime_period=200, sl_mult=3.0, slow_period=21, time_exit_bars=72, tp_mult=4.0)),
    Variant(name='TR08', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=12, regime_period=100, sl_mult=1.5, slow_period=26, time_exit_bars=72, tp_mult=5.0)),
    Variant(name='TR09', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=12, regime_period=100, sl_mult=2.0, slow_period=50, time_exit_bars=72, tp_mult=5.0)),
    Variant(name='TR10', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=12, regime_period=150, sl_mult=1.5, slow_period=21, time_exit_bars=72, tp_mult=5.0)),
    Variant(name='TR11', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=12, regime_period=150, sl_mult=2.0, slow_period=26, time_exit_bars=168, tp_mult=3.0)),
    Variant(name='TR12', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=12, regime_period=150, sl_mult=3.0, slow_period=50, time_exit_bars=168, tp_mult=3.0)),
    Variant(name='TR13', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=12, regime_period=200, sl_mult=2.0, slow_period=21, time_exit_bars=168, tp_mult=3.0)),
    Variant(name='TR14', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=12, regime_period=200, sl_mult=3.0, slow_period=26, time_exit_bars=168, tp_mult=3.0)),
    Variant(name='TR15', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=20, regime_period=100, sl_mult=1.5, slow_period=50, time_exit_bars=168, tp_mult=4.0)),
    Variant(name='TR16', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=20, regime_period=100, sl_mult=3.0, slow_period=21, time_exit_bars=168, tp_mult=4.0)),
    Variant(name='TR17', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=20, regime_period=150, sl_mult=1.5, slow_period=26, time_exit_bars=168, tp_mult=4.0)),
    Variant(name='TR18', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=20, regime_period=150, sl_mult=2.0, slow_period=50, time_exit_bars=168, tp_mult=5.0)),
    Variant(name='TR19', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=20, regime_period=200, sl_mult=1.5, slow_period=21, time_exit_bars=168, tp_mult=5.0)),
    Variant(name='TR20', family='trend_regime', direction_rule=trend_regime.DIRECTION_RULE, params=dict(fast_period=20, regime_period=200, sl_mult=2.0, slow_period=26, time_exit_bars=168, tp_mult=5.0)),
]

# --- atr_volatility (Long only on a channel_period-bar-high breakout while ATR% i...) ---
ATR_VOLATILITY_VARIANTS = [
    Variant(name='ATV01', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=20, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50)),
    Variant(name='ATV02', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=20, expansion_mult=1.1, sl_mult=2.0, time_exit_bars=72, tp_mult=4.0, vol_ma_period=50)),
    Variant(name='ATV03', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=20, expansion_mult=1.1, sl_mult=3.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=50)),
    Variant(name='ATV04', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=20, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50)),
    Variant(name='ATV05', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=20, expansion_mult=1.3, sl_mult=3.0, time_exit_bars=72, tp_mult=4.0, vol_ma_period=50)),
    Variant(name='ATV06', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=20, expansion_mult=1.5, sl_mult=1.5, time_exit_bars=168, tp_mult=3.0, vol_ma_period=100)),
    Variant(name='ATV07', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=20, expansion_mult=1.5, sl_mult=3.0, time_exit_bars=72, tp_mult=2.0, vol_ma_period=100)),
    Variant(name='ATV08', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=55, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=72, tp_mult=4.0, vol_ma_period=100)),
    Variant(name='ATV09', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=55, expansion_mult=1.1, sl_mult=2.0, time_exit_bars=168, tp_mult=3.0, vol_ma_period=100)),
    Variant(name='ATV10', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=55, expansion_mult=1.3, sl_mult=1.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=100)),
    Variant(name='ATV11', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=55, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=168, tp_mult=2.0, vol_ma_period=50)),
    Variant(name='ATV12', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=55, expansion_mult=1.3, sl_mult=3.0, time_exit_bars=168, tp_mult=4.0, vol_ma_period=50)),
    Variant(name='ATV13', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=55, expansion_mult=1.5, sl_mult=2.0, time_exit_bars=72, tp_mult=3.0, vol_ma_period=50)),
    Variant(name='ATV14', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=55, expansion_mult=1.5, sl_mult=3.0, time_exit_bars=168, tp_mult=2.0, vol_ma_period=50)),
    Variant(name='ATV15', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=100, expansion_mult=1.1, sl_mult=1.5, time_exit_bars=168, tp_mult=4.0, vol_ma_period=50)),
    Variant(name='ATV16', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=100, expansion_mult=1.1, sl_mult=3.0, time_exit_bars=72, tp_mult=3.0, vol_ma_period=100)),
    Variant(name='ATV17', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=100, expansion_mult=1.3, sl_mult=1.5, time_exit_bars=168, tp_mult=2.0, vol_ma_period=100)),
    Variant(name='ATV18', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=100, expansion_mult=1.3, sl_mult=2.0, time_exit_bars=168, tp_mult=4.0, vol_ma_period=100)),
    Variant(name='ATV19', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=100, expansion_mult=1.5, sl_mult=1.5, time_exit_bars=72, tp_mult=3.0, vol_ma_period=100)),
    Variant(name='ATV20', family='atr_volatility', direction_rule=atr_volatility.DIRECTION_RULE, params=dict(atr_period=14, channel_period=100, expansion_mult=1.5, sl_mult=2.0, time_exit_bars=168, tp_mult=2.0, vol_ma_period=100)),
]

# --- momentum_exhaustion (Short only when RSI>overbought_thresh AND ROC just turned do...) ---
MOMENTUM_EXHAUSTION_VARIANTS = [
    Variant(name='MEX01', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=70, roc_period=5, rsi_period=14, sl_mult=1.5, time_exit_bars=48, tp_mult=2.0)),
    Variant(name='MEX02', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=70, roc_period=5, rsi_period=14, sl_mult=2.0, time_exit_bars=96, tp_mult=3.0)),
    Variant(name='MEX03', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=70, roc_period=5, rsi_period=21, sl_mult=2.0, time_exit_bars=96, tp_mult=2.0)),
    Variant(name='MEX04', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=70, roc_period=10, rsi_period=14, sl_mult=2.0, time_exit_bars=48, tp_mult=3.0)),
    Variant(name='MEX05', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=70, roc_period=10, rsi_period=21, sl_mult=2.0, time_exit_bars=48, tp_mult=2.0)),
    Variant(name='MEX06', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=70, roc_period=14, rsi_period=14, sl_mult=2.0, time_exit_bars=48, tp_mult=2.0)),
    Variant(name='MEX07', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=70, roc_period=14, rsi_period=21, sl_mult=1.5, time_exit_bars=96, tp_mult=3.0)),
    Variant(name='MEX08', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=75, roc_period=5, rsi_period=14, sl_mult=1.5, time_exit_bars=96, tp_mult=2.0)),
    Variant(name='MEX09', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=75, roc_period=5, rsi_period=21, sl_mult=1.5, time_exit_bars=48, tp_mult=3.0)),
    Variant(name='MEX10', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=75, roc_period=10, rsi_period=14, sl_mult=1.5, time_exit_bars=48, tp_mult=2.0)),
    Variant(name='MEX11', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=75, roc_period=10, rsi_period=21, sl_mult=1.5, time_exit_bars=48, tp_mult=2.0)),
    Variant(name='MEX12', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=75, roc_period=10, rsi_period=21, sl_mult=2.0, time_exit_bars=96, tp_mult=3.0)),
    Variant(name='MEX13', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=75, roc_period=14, rsi_period=14, sl_mult=2.0, time_exit_bars=96, tp_mult=2.0)),
    Variant(name='MEX14', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=75, roc_period=14, rsi_period=21, sl_mult=2.0, time_exit_bars=48, tp_mult=3.0)),
    Variant(name='MEX15', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=80, roc_period=5, rsi_period=14, sl_mult=2.0, time_exit_bars=48, tp_mult=2.0)),
    Variant(name='MEX16', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=80, roc_period=5, rsi_period=21, sl_mult=2.0, time_exit_bars=48, tp_mult=2.0)),
    Variant(name='MEX17', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=80, roc_period=10, rsi_period=14, sl_mult=1.5, time_exit_bars=96, tp_mult=3.0)),
    Variant(name='MEX18', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=80, roc_period=10, rsi_period=21, sl_mult=1.5, time_exit_bars=96, tp_mult=2.0)),
    Variant(name='MEX19', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=80, roc_period=14, rsi_period=14, sl_mult=1.5, time_exit_bars=48, tp_mult=3.0)),
    Variant(name='MEX20', family='momentum_exhaustion', direction_rule=momentum_exhaustion.DIRECTION_RULE, params=dict(overbought_thresh=80, roc_period=14, rsi_period=21, sl_mult=1.5, time_exit_bars=48, tp_mult=2.0)),
]

# --- volume_orderflow (Long only on a volume-spike bar (volume > spike_mult x rolli...) ---
VOLUME_ORDERFLOW_VARIANTS = [
    Variant(name='VOF01', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=1.5, spike_mult=2.0, time_exit_bars=24, tp_mult=2.0, vol_ma_period=20)),
    Variant(name='VOF02', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=1.5, spike_mult=2.0, time_exit_bars=24, tp_mult=4.0, vol_ma_period=100)),
    Variant(name='VOF03', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=1.5, spike_mult=2.0, time_exit_bars=72, tp_mult=4.0, vol_ma_period=50)),
    Variant(name='VOF04', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=1.5, spike_mult=2.5, time_exit_bars=24, tp_mult=4.0, vol_ma_period=20)),
    Variant(name='VOF05', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=1.5, spike_mult=2.5, time_exit_bars=72, tp_mult=3.0, vol_ma_period=100)),
    Variant(name='VOF06', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=1.5, spike_mult=3.0, time_exit_bars=24, tp_mult=3.0, vol_ma_period=50)),
    Variant(name='VOF07', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=1.5, spike_mult=3.0, time_exit_bars=72, tp_mult=3.0, vol_ma_period=20)),
    Variant(name='VOF08', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=2.0, spike_mult=2.0, time_exit_bars=24, tp_mult=2.0, vol_ma_period=100)),
    Variant(name='VOF09', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=2.0, spike_mult=2.0, time_exit_bars=72, tp_mult=2.0, vol_ma_period=50)),
    Variant(name='VOF10', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=2.0, spike_mult=2.5, time_exit_bars=24, tp_mult=2.0, vol_ma_period=20)),
    Variant(name='VOF11', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=2.0, spike_mult=2.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=20)),
    Variant(name='VOF12', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=2.0, spike_mult=2.5, time_exit_bars=72, tp_mult=4.0, vol_ma_period=100)),
    Variant(name='VOF13', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=2.0, spike_mult=3.0, time_exit_bars=24, tp_mult=4.0, vol_ma_period=50)),
    Variant(name='VOF14', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=2.0, spike_mult=3.0, time_exit_bars=72, tp_mult=4.0, vol_ma_period=20)),
    Variant(name='VOF15', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=3.0, spike_mult=2.0, time_exit_bars=24, tp_mult=3.0, vol_ma_period=100)),
    Variant(name='VOF16', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=3.0, spike_mult=2.0, time_exit_bars=72, tp_mult=3.0, vol_ma_period=50)),
    Variant(name='VOF17', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=3.0, spike_mult=2.5, time_exit_bars=24, tp_mult=3.0, vol_ma_period=20)),
    Variant(name='VOF18', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=3.0, spike_mult=2.5, time_exit_bars=72, tp_mult=2.0, vol_ma_period=100)),
    Variant(name='VOF19', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=3.0, spike_mult=3.0, time_exit_bars=24, tp_mult=2.0, vol_ma_period=50)),
    Variant(name='VOF20', family='volume_orderflow', direction_rule=volume_orderflow.DIRECTION_RULE, params=dict(sl_mult=3.0, spike_mult=3.0, time_exit_bars=72, tp_mult=2.0, vol_ma_period=20)),
]

# --- ml_classifier (Long only when the rolling-retrained classifier's P(up) >= c...) ---
ML_CLASSIFIER_VARIANTS = [
    Variant(name='MLC01', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.55, horizon=6, lookback_bars=480, retrain_every=168, rsi_period=14)),
    Variant(name='MLC02', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.55, horizon=6, lookback_bars=720, retrain_every=168, rsi_period=14)),
    Variant(name='MLC03', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.55, horizon=12, lookback_bars=480, retrain_every=168, rsi_period=14)),
    Variant(name='MLC04', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.55, horizon=12, lookback_bars=1440, retrain_every=168, rsi_period=14)),
    Variant(name='MLC05', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.55, horizon=24, lookback_bars=720, retrain_every=168, rsi_period=14)),
    Variant(name='MLC06', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.55, horizon=48, lookback_bars=480, retrain_every=168, rsi_period=14)),
    Variant(name='MLC07', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.55, horizon=48, lookback_bars=720, retrain_every=168, rsi_period=14)),
    Variant(name='MLC08', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.6, horizon=6, lookback_bars=480, retrain_every=168, rsi_period=14)),
    Variant(name='MLC09', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.6, horizon=6, lookback_bars=1440, retrain_every=168, rsi_period=14)),
    Variant(name='MLC10', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.6, horizon=12, lookback_bars=720, retrain_every=168, rsi_period=14)),
    Variant(name='MLC11', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.6, horizon=24, lookback_bars=480, retrain_every=168, rsi_period=14)),
    Variant(name='MLC12', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.6, horizon=24, lookback_bars=720, retrain_every=168, rsi_period=14)),
    Variant(name='MLC13', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.6, horizon=48, lookback_bars=480, retrain_every=168, rsi_period=14)),
    Variant(name='MLC14', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.6, horizon=48, lookback_bars=1440, retrain_every=168, rsi_period=14)),
    Variant(name='MLC15', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.65, horizon=6, lookback_bars=720, retrain_every=168, rsi_period=14)),
    Variant(name='MLC16', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.65, horizon=12, lookback_bars=480, retrain_every=168, rsi_period=14)),
    Variant(name='MLC17', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.65, horizon=12, lookback_bars=720, retrain_every=168, rsi_period=14)),
    Variant(name='MLC18', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.65, horizon=24, lookback_bars=480, retrain_every=168, rsi_period=14)),
    Variant(name='MLC19', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.65, horizon=24, lookback_bars=1440, retrain_every=168, rsi_period=14)),
    Variant(name='MLC20', family='ml_classifier', direction_rule=ml_classifier.DIRECTION_RULE, params=dict(confidence_threshold=0.65, horizon=48, lookback_bars=720, retrain_every=168, rsi_period=14)),
]

ALL_VARIANTS = TREND_REGIME_VARIANTS + ATR_VOLATILITY_VARIANTS + MOMENTUM_EXHAUSTION_VARIANTS + VOLUME_ORDERFLOW_VARIANTS + ML_CLASSIFIER_VARIANTS

assert len(ALL_VARIANTS) == 100, len(ALL_VARIANTS)
assert len({v.name for v in ALL_VARIANTS}) == 100  # no duplicate names