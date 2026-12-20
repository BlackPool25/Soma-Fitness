"""Unit regressions for ML / safety fixes from the v1.2 release."""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ml.readiness import acwr, readiness_score  # noqa: E402
from app.ml.running import riegel, running_predictions  # noqa: E402
from app.ml.strength import (  # noqa: E402
    _round_to_increment,
    e1rm,
    recommend_next,
    safe_rir,
    set_volume,
    strength_trend,
    summarize_history,
)
from app.ml.tdee import recommended_intake  # noqa: E402
from app.services.analytics import protein_hit  # noqa: E402


def test_recommended_intake_contract():
    loss = recommended_intake(2700, 0.5, 2700, "calibrated")
    assert loss["calories"] == 2150
    assert loss["expected_rate_kg_wk"] == 0.5
    assert 0 < loss["deficit_kcal"] <= 700
    # very aggressive pace is clipped at 700 kcal/day
    assert recommended_intake(2700, 2.0, 2700, "calibrated")["calories"] == 2000
    # floor
    low = recommended_intake(1500, 0.75, 1500, "calibrated")
    assert low["calories"] == 1400 and low["floor_warning"] is True
    # maintenance and lean gain (negative goal rate)
    assert recommended_intake(2400, 0, 2400, "calibrated")["calories"] == 2400
    gain = recommended_intake(2700, -0.25, 2700, "calibrated")
    assert gain["calories"] > 2700
    assert recommended_intake(None, 0.5)["calories"] is None


def test_riegel_limits_and_sub_km_runs():
    assert riegel(5000, 1500, 10000) is not None
    assert riegel(5000, 1500, 1000) is None        # 0.2x -> outside 0.5-2x
    assert riegel(5000, 1500, 30000) is None        # 6x -> invalid
    short = running_predictions(0.8, 3.0)
    assert short["valid"] is False and short["vdot"] is None
    ok = running_predictions(5.0, 25.0)
    assert ok["valid"] is True and ok["vdot"] > 20
    assert ok["predictions"]["marathon"]["riegel_display"] is None  # >2x reference


def test_readiness_does_not_fabricate_load_component():
    r = readiness_score(8, 4, 1, 4, 4, None, True)
    assert "load" not in r["components"]
    assert r["score"] >= 80
    partial = readiness_score(8, None, None, None, None, None, True, complete=False)
    assert partial["estimated"] is True
    # no ACWR zone when there are no sessions
    assert acwr([], date(2026, 2, 1))["zone"] == "none"


def test_protein_threshold_is_100_percent():
    assert protein_hit(159, 160) is False
    assert protein_hit(159.5, 160) is True  # 99.5% rounding tolerance
    assert protein_hit(160, 160) is True
    assert protein_hit(100, 0) is False


def test_strength_rounding_aids_and_full_set_requirement():
    # Half-up station rounding (17.5 / 22.5 -> 20 with 5 kg increment; 50 stays 50)
    assert _round_to_increment(17.5, 5) == 20
    assert _round_to_increment(22.5, 5) == 25
    assert _round_to_increment(50, 5) == 50
    # base resistance is respected
    assert _round_to_increment(17.5, 5, base=10) == 20
    assert _round_to_increment(12, 5, base=10) == 10

    # Dumbbell tonnage doubles; assisted/bodyweight do not count external tonnage
    assert set_volume(20, 10, "dumbbell") == 400
    assert set_volume(20, 10, "machine") == 200
    assert set_volume(40, 10, "assisted") == 0
    assert set_volume(0, 10, "bodyweight") == 0

    ex = {"id": 1, "name": "Machine press", "muscle_group": "chest", "load_type": "machine", "increment_kg": 5}
    # single logged set does NOT trigger increase even if it hit rep max
    one = [{"session_id": 1, "date": "2026-01-01", "weight_kg": 50, "reps": 12, "rir": 2, "set_number": 1, "is_warmup": 0}]
    rec = recommend_next(ex, one, None, 3, 8, 12, 2, 90)
    assert rec["action"] == "hold"
    # all planned sets at top -> increase by station increment
    three = [dict(one[0], set_number=i) for i in (1, 2, 3)]
    rec3 = recommend_next(ex, three, None, 3, 8, 12, 2, 90)
    assert rec3["action"] == "increase" and rec3["suggested_weight_kg"] == 55
    # worst set below rep_min on majority -> decrease
    bad = [dict(one[0], reps=r, set_number=i + 1) for i, r in enumerate([6, 6, 10])]
    assert recommend_next(ex, bad, None, 3, 8, 12, 2, 90)["action"] == "decrease"

    # missing RIR is treated as 2, never as failure (0)
    assert safe_rir(None) == 2 and safe_rir(1.5) == 1.5 and safe_rir("bad") == 2
    assert e1rm(100, 8, safe_rir(None)) == e1rm(100, 10, 0)

    # low readiness: hold, RIR 3, one fewer set; no decreases
    rec_low = recommend_next(ex, three, None, 4, 8, 12, 2, 90, readiness={"score": 58})
    assert rec_low["action"] == "hold" and rec_low["target_rir"] == 3 and rec_low["sets_planned"] == 3
    rec_recover = recommend_next(ex, three, None, 4, 8, 12, 2, 90, readiness={"score": 40})
    assert rec_recover["sets_planned"] == 3 and rec_recover["action"] == "hold"  # max(1, round(4*0.7)) = 3
    # deload overrides to 2 sets, RIR 3, ~20% lighter
    rec_deload = recommend_next(ex, three, None, 4, 8, 12, 2, 90, deload=True)
    assert rec_deload["action"] == "deload" and rec_deload["sets_planned"] == 2 and rec_deload["suggested_weight_kg"] == 40

    # assisted: lower assistance is harder; hitting all reps reduces assistance
    ex_assist = {"id": 2, "name": "Assisted dip", "muscle_group": "triceps", "load_type": "assisted", "increment_kg": 5}
    a_sets = [{"session_id": 1, "date": "2026-01-01", "weight_kg": 25, "reps": 12, "rir": 2, "set_number": i, "is_warmup": 0} for i in (1, 2, 3)]
    a_rec = recommend_next(ex_assist, a_sets, None, 3, 10, 12, 2, 90)
    assert a_rec["action"] == "increase" and a_rec["suggested_weight_kg"] == 20

    # bodyweight: 0 kg logs are kept and progress reps
    ex_bw = {"id": 3, "name": "Back extension", "muscle_group": "hamstrings", "load_type": "bodyweight", "increment_kg": 0}
    bw_sets = [{"session_id": 1, "date": "2026-01-01", "weight_kg": 0, "reps": 15, "rir": 2, "set_number": i, "is_warmup": 0} for i in (1, 2, 3)]
    bw_sessions = summarize_history(bw_sets, load_type="bodyweight")
    assert len(bw_sessions) == 1 and bw_sessions[0]["e1rm"] == 0
    bw_rec = recommend_next(ex_bw, bw_sets, None, 3, 12, 15, 2, 60)
    assert bw_rec["action"] == "increase" and bw_rec["suggested_weight_kg"] == 0
    assert all(t["reps"] > 15 for t in bw_rec["targets"])

    # baseline 20x12 at target on a 5 kg station -> bumps to 25 (half-up, not banker's 20)
    ex_base = {"id": 4, "name": "Machine press", "muscle_group": "chest", "load_type": "machine", "increment_kg": 5}
    base_rec = recommend_next(ex_base, [], {"weight_kg": 20, "reps": 12, "rir": 2}, 3, 8, 12, 2, 90)
    assert base_rec["suggested_weight_kg"] == 25.0


def test_plateau_needs_21_days_and_real_progress():
    flat = []
    for i in range(5):
        d = (date(2026, 1, 1) + timedelta(days=7 * i)).isoformat()
        flat.append({"session_id": 10 + i, "date": d, "weight_kg": 20, "reps": 9, "rir": 2, "set_number": 1, "is_warmup": 0})
    tr = strength_trend(summarize_history(flat))
    assert tr["plateau"] is True
    # tiny +0.01 noise does not reset the plateau clock
    noisy = [dict(r, weight_kg=20.0 + (0.01 if i == 4 else 0.0)) for i, r in enumerate(flat)]
    assert strength_trend(summarize_history(noisy))["plateau"] is True
