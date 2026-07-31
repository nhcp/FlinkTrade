"""
Pre-registered manifest: 7 swept families + D5 (mandatory control) + D2
(optional bookend). Exact mirror of docs/research-pipeline.md — do not edit
parameters here after run_screen.py has been run once; add new entries
instead.
"""
from engine import VariantConfig

D5_CONTROL = VariantConfig(name="D5_control", family="control")

D2_NO_LOSS_LIMIT = VariantConfig(
    name="D2_no_loss_limit_weekly_exit", family="bookend",
    disable_loss_limit=True, weekly_force_exit=True,
)

F1_BASKET_CAP = [
    VariantConfig(name="F1a_maxlots_4", family="F1_basket_cap", max_lots=4),
    VariantConfig(name="F1b_maxlots_6", family="F1_basket_cap", max_lots=6),
    VariantConfig(name="F1c_maxlots_8", family="F1_basket_cap", max_lots=8),
    VariantConfig(name="F1d_maxlots_12", family="F1_basket_cap", max_lots=12),
    VariantConfig(name="F1e_notional_2000", family="F1_basket_cap", max_notional_usd=2000.0),
    VariantConfig(name="F1f_notional_3000", family="F1_basket_cap", max_notional_usd=3000.0),
    VariantConfig(name="F1g_notional_4000", family="F1_basket_cap", max_notional_usd=4000.0),
]

F2_DRIFT_GATE = [
    VariantConfig(name="F2a_drift_-0.25", family="F2_drift_gate", drift_gate_pct=-0.0025),
    VariantConfig(name="F2b_drift_-0.50", family="F2_drift_gate", drift_gate_pct=-0.0050),
    VariantConfig(name="F2c_drift_-0.75", family="F2_drift_gate", drift_gate_pct=-0.0075),
    VariantConfig(name="F2d_drift_-1.00", family="F2_drift_gate", drift_gate_pct=-0.0100),
]

F3_ATR_SCALED_EXIT = [
    VariantConfig(name="F3a_atrmult_1.5", family="F3_atr_exit", atr_loss_mult=1.5),
    VariantConfig(name="F3b_atrmult_2.0", family="F3_atr_exit", atr_loss_mult=2.0),
    VariantConfig(name="F3c_atrmult_2.5", family="F3_atr_exit", atr_loss_mult=2.5),
    VariantConfig(name="F3d_atrmult_3.0", family="F3_atr_exit", atr_loss_mult=3.0),
]

F4_TIME_EXIT = [
    VariantConfig(name="F4a_time_24h", family="F4_time_exit", time_exit_hours=24),
    VariantConfig(name="F4b_time_48h", family="F4_time_exit", time_exit_hours=48),
    VariantConfig(name="F4c_time_72h", family="F4_time_exit", time_exit_hours=72),
    VariantConfig(name="F4d_time_96h", family="F4_time_exit", time_exit_hours=96),
]

F5_TAPER_VOL_SIZE = [
    VariantConfig(name="F5a_taper_0.9", family="F5_sizing", taper_decay=0.9),
    VariantConfig(name="F5b_taper_0.8", family="F5_sizing", taper_decay=0.8),
    VariantConfig(name="F5c_taper_0.7", family="F5_sizing", taper_decay=0.7),
    VariantConfig(name="F5d_vol_scaled", family="F5_sizing", vol_scale=True),
]

F6_FAST_TREND_GATE = [
    VariantConfig(name="F6a_ema9_21", family="F6_trend_gate", ema_fast=9, ema_slow=21),
    VariantConfig(name="F6b_ema12_26", family="F6_trend_gate", ema_fast=12, ema_slow=26),
    VariantConfig(name="F6c_ema20_50", family="F6_trend_gate", ema_fast=20, ema_slow=50),
]

F7_COOLDOWN = [
    VariantConfig(name="F7a_cooldown_1", family="F7_cooldown", cooldown_slots=1),
    VariantConfig(name="F7b_cooldown_2", family="F7_cooldown", cooldown_slots=2),
    VariantConfig(name="F7c_cooldown_3", family="F7_cooldown", cooldown_slots=3),
]

ALL_FAMILIES = [
    F1_BASKET_CAP, F2_DRIFT_GATE, F3_ATR_SCALED_EXIT, F4_TIME_EXIT,
    F5_TAPER_VOL_SIZE, F6_FAST_TREND_GATE, F7_COOLDOWN,
]

ALL_SWEEP_POINTS = [v for fam in ALL_FAMILIES for v in fam]
ALL_VARIANTS = [D5_CONTROL] + ALL_SWEEP_POINTS + [D2_NO_LOSS_LIMIT]
