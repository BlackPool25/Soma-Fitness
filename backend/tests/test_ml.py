"""ML unit tests: run with `pytest backend/tests` from repo root."""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ml.bodycomp import body_composition, navy_bodyfat_male  # noqa: E402
from app.ml.readiness import acwr, readiness_score, session_load  # noqa: E402
from app.ml.running import cardio_calories, running_predictions, vdot_from_race  # noqa: E402
from app.ml.strength import e1rm, recommend_next, strength_trend, summarize_history  # noqa: E402
from app.ml.tdee import (  # noqa: E402
    date_grid,
    forecast_weight,
    kalman_energy_balance,
    recommended_intake,
)


def test_e1rm_rir():
    assert 100 * (1 + 10 / 30) == e1rm(100, 10, 0)
    assert e1rm(100, 8, 2) == e1rm(100, 10, 0)
    assert e1rm(0, 10, 0) == 0


def test_kalman_recovers_tdee_from_clean_data():
    # True TDEE 2700; intake 2200 -> loss 500/7700 kg/day with 0.4 kg scale noise
    start = date(2026, 1, 1)
    rng = __import__("random").Random(3)
    dates, weights, intakes = [], [], []
    true_w = 82.0
    for i in range(60):
        d = start + timedelta(days=i)
        intake = 2200 + rng.gauss(0, 80)
        true_w += (intake - 2700) / 7700
        obs = round(true_w + rng.gauss(0, 0.25), 2) if i % 1 == 0 else None
        dates.append(d.isoformat())
        weights.append(obs)
        intakes.append(round(intake))
    res = kalman_energy_balance(dates, weights, intakes, prior_tdee=2500, fallback_weight=82)
    assert 2450 <= res["adaptive_tdee"] <= 2950, res["adaptive_tdee"]
    assert res["rate_kg_wk"] < -0.2
    assert res["confidence"] in ("building", "calibrated")
    assert len(res["series"]) == 60


def test_kalman_handles_sparse_and_empty():
    empty = kalman_energy_balance(date_grid(date(2026, 1, 1), date(2026, 1, 5)), [None] * 5, [None] * 5, 2600, 80)
    assert empty["weight_days"] == 0 and empty["confidence"] == "calibrating"
    # weight logged only twice
    w = [None, 82.0, None, None, 81.8]
    res = kalman_energy_balance(date_grid(date(2026, 1, 1), date(2026, 1, 5)), w, [None] * 5, 2600, 82)
    assert res["weight_days"] == 2
    assert abs(res["trend_weight_kg"] - res["series"][-1]["trend_weight"]) < 0.25


def test_recommended_intake():
    r = recommended_intake(2700, 0.5, 2700, "calibrated")
    assert r["calories"] == 2150  # 0.5 kg/wk = 550 kcal deficit
    assert 0.4 < r["expected_rate_kg_wk"] < 0.6
    r2 = recommended_intake(2700, 0.5, 2700, "calibrating")
    assert 2150 <= r2["calories"] <= 2250


def test_forecast_monotonic_and_bounded():
    start = 82.0
    fc = forecast_weight(start, 22, 2700, 150, 2200, 160, weeks=12, training_days=5)
    assert fc["end"]["weight"] < start
    assert 73 <= fc["end"]["weight"] <= 80
    assert fc["end"]["low"] < fc["end"]["weight"] < fc["end"]["high"]
    assert len(fc["weekly"]) == 13
    # maintenance around TDEE => nearly flat
    flat = forecast_weight(start, 20, 2700, 100, 2700, 160, weeks=8, training_days=5)
    assert abs(flat["end"]["weight"] - start) < 1.2


def test_bodycomp_navy():
    bf = navy_bodyfat_male(88, 38, 175)
    assert bf is not None and 15 <= bf <= 40
    comp = body_composition(82, 175, 88, 38, sex="male", age=25)
    assert comp["lean_mass_kg"] and comp["fat_mass_kg"] and comp["bmi"]
    assert comp["lean_mass_kg"] + comp["fat_mass_kg"] == 82


def _set(sid, d, w, reps, rir, num=1):
    return {"session_id": sid, "date": d, "weight_kg": w, "reps": reps, "rir": rir, "set_number": num, "is_warmup": 0}


def test_strength_progression_and_plateau():
    hist = [_set(1, "2026-01-01", 20, 12, 2), _set(1, "2026-01-01", 20, 12, 2, 2), _set(1, "2026-01-01", 20, 12, 2, 3)]
    sessions = summarize_history(hist)
    assert len(sessions) == 1 and sessions[0]["e1rm"] > 20
    ex = {"id": 1, "name": "Incline DB Press", "muscle_group": "chest", "load_type": "dumbbell", "increment_kg": 2.5}
    rec = recommend_next(ex, hist, None, 3, 8, 12, 2, 90)
    assert rec["action"] == "increase"
    assert rec["suggested_weight_kg"] == 22.5
    assert [t["reps"] for t in rec["targets"]] == [8, 8, 8]
    # hold scenario: reps mid-range
    hist2 = [_set(1, "2026-01-01", 20, 9, 2)]
    rec2 = recommend_next(ex, hist2, None, 3, 8, 12, 2, 90)
    assert rec2["action"] == "hold" and rec2["suggested_weight_kg"] == 20
    assert rec2["targets"][0]["reps"] == 10
    # readiness low turns increase into hold
    rec3 = recommend_next(ex, hist, None, 3, 8, 12, 2, 90, readiness={"score": 40})
    assert rec3["action"] == "hold"
    # baseline calibration
    rec4 = recommend_next(ex, [], {"weight_kg": 20, "reps": 8, "rir": 2}, 3, 8, 12, 2, 90)
    assert rec4["action"] == "calibrate" and rec4["suggested_weight_kg"] == 20
    # empty history
    rec5 = recommend_next(ex, [], None, 3, 8, 12, 2, 90)
    assert rec5["suggested_weight_kg"] is None and rec5["action"] == "calibrate"
    # plateau: 5 sessions identical over 4 weeks
    flat = []
    for i in range(5):
        d = (date(2026, 1, 1) + timedelta(days=7 * i)).isoformat()
        flat.append(_set(10 + i, d, 20, 9, 2))
    tr = strength_trend(summarize_history(flat))
    assert tr["plateau"] is True


def test_readiness_and_acwr():
    loads = [((date(2026, 2, 1) + timedelta(days=i)).isoformat(), 500.0) for i in range(28)]
    ac = acwr(loads, date(2026, 2, 28))
    assert ac["zone"] == "optimal", ac
    r = readiness_score(8, 4, 1, 4, 4, ac["ratio"], True)
    assert 80 <= r["score"] <= 100
    low = readiness_score(5, 1, 5, 1, 2, 1.8, True)
    assert low["score"] < 55 and low["label"] == "Recover"
    none = readiness_score(None, None, None, None, None, None, False)
    assert none["score"] is None and none["estimated"]
    assert session_load(60, 8) == 480


def test_running_and_cardio():
    v = vdot_from_race(5000, 25 * 60)
    assert 35 <= v <= 50
    p = running_predictions(5.0, 25.0)
    assert p["predictions"]["10k"]["seconds"] > p["predictions"]["5k"]["seconds"]
    assert p["predictions"]["half"]["seconds"] > p["predictions"]["10k"]["seconds"]
    assert p["predictions"]["5k"]["display"] == "25:00"
    kcal = cardio_calories("incline_walk", 25, 86, speed_kmh=4.2, incline_pct=10)
    assert 150 < kcal < 450
    assert cardio_calories("run", 30, 80, speed_kmh=10) > cardio_calories("walk", 30, 80, speed_kmh=5)
