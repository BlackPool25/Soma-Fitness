"""Calibration harness: rolling-origin backtests for the TDEE filter and forecast cone.

These tests are deterministic and use synthetic ground truth, so they can run in CI
without personal data. They document model accuracy and known limitations:
- clean energy-balance data: TDEE MAE should stay small and 90% CI should cover truth;
- sparse logging with unlogged snacks: TDEE is biased low (conservative), covered by CI;
- forecast p10-p90 cone should cover the deterministic energy-balance end weight.
"""
from __future__ import annotations

import random
import statistics
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ml.tdee import forecast_weight, kalman_energy_balance  # noqa: E402


def _synthetic(days: int = 140, true_tdee: float = 2700.0, seed: int = 42):
    start = date(2026, 1, 1)
    rng = random.Random(seed)
    dates: list[str] = []
    weights: list[float] = []
    intakes: list[float] = []
    true_w = 82.0
    for i in range(days):
        intake = 2200.0 + rng.gauss(0, 100.0)
        true_w += (intake - true_tdee) / 7700.0
        dates.append((start + timedelta(days=i)).isoformat())
        weights.append(round(true_w + rng.gauss(0, 0.3), 2))
        intakes.append(round(intake))
    return dates, weights, intakes


def test_rolling_origin_tdee_clean_data():
    dates, weights, intakes = _synthetic()
    true_tdee = 2700.0
    errors: list[float] = []
    coverage = 0
    origins = 0
    for origin in range(60, len(dates) + 1, 7):
        res = kalman_energy_balance(
            dates[:origin], weights[:origin], intakes[:origin],
            prior_tdee=2500.0, fallback_weight=82.0,
        )
        est = res["adaptive_tdee"]
        assert est is not None
        errors.append(est - true_tdee)
        lo, hi = res["tdee_ci"]
        assert lo < est < hi
        coverage += int(lo <= true_tdee <= hi)
        origins += 1
    mae = statistics.mean(abs(e) for e in errors)
    assert origins >= 10
    assert mae < 150.0, f"TDEE rolling MAE regressed: {mae:.1f} kcal"
    assert coverage / origins >= 0.8, f"90% CI coverage too low: {coverage}/{origins}"


def test_rolling_origin_sparse_logging_bias_is_documented():
    """Missing days with unlogged snacks bias TDEE low; CI should still mostly cover."""
    start = date(2026, 1, 1)
    rng = random.Random(11)
    true_tdee = 2700.0
    true_w = 82.0
    dates, weights, logged = [], [], []
    for i in range(140):
        logged_kcal = 2200.0 + rng.gauss(0, 100.0)
        missing = rng.random() < 0.5
        actual = logged_kcal + (250.0 if missing else 0.0)
        true_w += (actual - true_tdee) / 7700.0
        dates.append((start + timedelta(days=i)).isoformat())
        weights.append(round(true_w + rng.gauss(0, 0.3), 2))
        logged.append(None if missing else round(logged_kcal))
    errors, coverage, origins = [], 0, 0
    for origin in range(70, len(dates) + 1, 7):
        res = kalman_energy_balance(
            dates[:origin], weights[:origin], logged[:origin], prior_tdee=2500.0, fallback_weight=82.0,
        )
        errors.append(res["adaptive_tdee"] - true_tdee)
        lo, hi = res["tdee_ci"]
        coverage += int(lo <= true_tdee <= hi)
        origins += 1
    bias = statistics.mean(errors)
    assert bias < 0, "Expected conservative (low) TDEE bias when unlogged snacks are missed"
    assert abs(bias) < 350.0
    assert coverage / origins >= 0.7


def test_forecast_cone_covers_deterministic_energy_balance():
    start, tdee, intake, weeks = 82.0, 2700.0, 2200.0, 12
    days = weeks * 7
    true_end = start + (intake - tdee) * days / 7700.0
    covered = 0
    medians = []
    for seed in range(1, 26):
        fc = forecast_weight(start, 22.0, tdee, 150.0, intake, 160.0, weeks=weeks, training_days=5, seed=seed)
        end = fc["end"]
        assert end["low"] < end["weight"] < end["high"]
        covered += int(end["low"] <= true_end <= end["high"])
        medians.append(end["weight"])
    assert covered / 25 >= 0.8
    assert abs(statistics.median(medians) - true_end) < 1.5


def test_tdee_without_weight_is_null_not_fabricated():
    days = [f"2026-01-0{i}" for i in range(1, 6)]
    res = kalman_energy_balance(days, [None] * 5, [2200] * 5, prior_tdee=2500.0, fallback_weight=None)
    assert res["trend_weight_kg"] is None
    assert res["adaptive_tdee"] is None
    assert res["tdee_ci"] is None
    assert res["confidence"] == "calibrating"
