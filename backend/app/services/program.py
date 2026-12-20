"""Training-block periodisation: 12-week recomp block + grow phases + playbook.

Dates are derived from `programs.start_date` so the dashboard always knows the
current week, planned deloads, the week-7 diet break, grow-phase targets and
the anti-plateau / exam-week / travel protocols.
"""
from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from ..routers import helpers as h


def _phases(cal: float, prot: float) -> list[dict[str, Any]]:
    maint = round(cal + 450, -1)  # rough maintenance once the cut ends
    grow_cal = round(maint + 150, -1)
    p_lo, p_hi = round(prot - 5), round(prot + 5)
    grow_prot = round(prot)
    return [
        {"key": "foundation", "label": "Foundation", "week_start": 1, "week_end": 4,
         "training": "Learn movements; RIR 3 → 2; double progression; arms ~13 direct sets/week.",
         "food_cardio": f"Full food log; ~{round(cal)} kcal & {p_lo}–{p_hi} g protein; 8k steps; incline walks 2–3×/wk.",
         "checkpoint": "Week 0 + Week 4 photos, 7-day weight, waist, arm tape."},
        {"key": "deload_1", "label": "Deload", "week_start": 5, "week_end": 5,
         "training": "Same exercises, 2 sets each, ~20% lighter. No PR chasing.",
         "food_cardio": "Calories and protein unchanged · sleep priority.",
         "checkpoint": "Energy returns; minor aches settle."},
        {"key": "build", "label": "Build", "week_start": 6, "week_end": 9,
         "training": "Push loads; add a set to arms if fresh; main lifts heavier (6–10 reps).",
         "food_cardio": f"Steps 9–10k; Week 7: 5–7 day diet break at maintenance (~{maint} kcal), protein unchanged.",
         "checkpoint": "Week 8 photos, waist and arm tape."},
        {"key": "deload_2", "label": "Deload", "week_start": 10, "week_end": 10,
         "training": "2 sets, lighter loads · keep protein high.",
         "food_cardio": "Calories same · protect sleep.",
         "checkpoint": "Ready for the final push."},
        {"key": "finish", "label": "Finish", "week_start": 11, "week_end": 12,
         "training": "New arm variations, 10–15 reps; chase rep PRs.",
         "food_cardio": "Final trim only if waist stalls; steps 10k.",
         "checkpoint": "Week 12 full comparison → decide mini-cut or maintain."},
        {"key": "grow_reverse", "label": "Grow · Reverse", "week_start": 13, "week_end": 14,
         "training": "Keep the 5-day split; start Accumulate block.",
         "food_cardio": f"Add 100–150 kcal/day (mostly carbs) each week to maintenance (~{maint} kcal). Protein stays {p_lo}–{p_hi} g.",
         "checkpoint": "Weight +0.5–1 kg (glycogen + water), energy returns — this is not fat."},
        {"key": "grow_accumulate", "label": "Grow · Accumulate", "week_start": 15, "week_end": 18,
         "training": "8–12 reps, RIR 2; add reps weekly; 14–16 biceps sets.",
         "food_cardio": f"~{grow_cal} kcal (+200–300 surplus), protein {grow_prot}–{grow_prot + 10} g.",
         "checkpoint": "Photos + arm tape at Week 18."},
        {"key": "grow_intensify", "label": "Grow · Intensify", "week_start": 19, "week_end": 22,
         "training": "6–10 reps heavier on main lifts; arms 16–18 sets.",
         "food_cardio": "Same calories; adjust ±100 kcal from 2-week weight trend.",
         "checkpoint": "Bench, pulldown, row and leg press loads climbing."},
        {"key": "grow_volume", "label": "Grow · Volume", "week_start": 23, "week_end": 26,
         "training": "10–15 reps, biceps 18–20 sets, new arm variations.",
         "food_cardio": "Same calories; if waist jumps >2 cm, trim 100 kcal.",
         "checkpoint": "Photos + arm tape at Week 26; abs still visible."},
        {"key": "grow_decide", "label": "Grow · Decide", "week_start": 27, "week_end": 28,
         "training": "Deload, then restart the wave or begin a mini-cut.",
         "food_cardio": "Maintenance for 1–2 weeks.",
         "checkpoint": "Mini-cut 4–6 weeks if body fat >15–16%."},
    ]


PROTOCOLS = [
    {"title": "Warm-up (every session)", "body": "5–6 min easy incline walk + arm circles / band pull-aparts / leg swings + 2 ramp sets of the first lift (~50% and ~75%). Main lifts ~8–52 min, arms & core ~52–65 min; optional 10 min easy 9/6 incline walk at the end. Phone on Do Not Disturb except music/log."},
    {"title": "Swap library — machine busy or ache?", "body": "Incline DB Press → Incline Machine Press or Flat Dumbbell Bench Press · Chest-Supported Row → Seated Cable Row or Single-Arm Dumbbell Row · Lat Pulldown → Assisted Pull-Up Machine or Straight-Arm Pulldown · Dumbbell Lateral Raise → Cable Lateral Raise · EZ-Bar Curl → Dumbbell Curl or Hammer Curl · Seated Leg Curl → Lying Leg Curl · Hip Thrust → Hip Abduction Machine or Single-Leg Press · Leg Press → Hack Squat or Single-Leg Press (avoid pain). Swap freely and log the swap."},
    {"title": "Arm priority & weekly set targets", "body": "Direct sets/week targets: biceps 13–15 (last set RIR 1, 2–3 s lowering, full stretch, no swinging), triceps 10–11, lateral delts 7–9, chest 12, back 16–19, quads 14–16, hamstrings 9, glutes 9, calves 11. Every muscle 2×/week. Optional if fresh: 2 × 12 cable curls at the end of Push — arms get three touches this week."},
    {"title": "Deload weeks 5 & 10", "body": "Same exercises, 2 sets each, ~20% lighter — no PR chasing. Keep protein and calories steady; sleep priority. Change one arm variation each block (e.g. preacher → incline curl; pushdown → overhead extension). If legs are sore, keep leg press but drop one set — never skip the whole session."},
    {"title": "Head game — keep showing up", "body": "Progress = the logbook, not how the mirror feels on a Tuesday. Comparison is banned: compare to your baseline photo and last week's log only. Never zero — a 20-min walk, 3 exercises or a protein-hit day keeps the identity alive. Prep the night before (bag, tiffin, workout open, shoes by the door). Motivation follows action: start with 5 minutes. After a bad meal or day: next meal normal, next session as scheduled — no punishment cardio. If anxiety spikes, train at quieter hours and cut to the 4 exercises you know best; professional support is a strength."},
    {"title": "The 3-week plateau rule", "body": "Never call a plateau from one flat week. Call it only when 3 weeks in a row: 7-day average weight flat AND waist unchanged AND photos unchanged AND lifts not moving. Flat scale + smaller waist + stronger lifts = recomposition working; change nothing."},
    {"title": "Fix order — change one thing at a time", "body": "1. Sleep & recovery (<7 h or stressed?) → 2. Log accuracy (weigh oil, paneer, soya, roti, peanut butter, small bites) → 3. Move more (+1,500 steps or a 20-min incline walk) → 4. Trim 100–150 kcal (keep protein fixed) → 5. Training stuck? Swap variation/rep range for 4 weeks or deload."},
    {"title": "Exam / fest / crunch week minimum", "body": "2 × 35 min full-body sessions (e.g. Wed & Sat). A: Leg press 2×10 · Incline press 2×10 · Row 2×10 · Lateral raise 2×15 · Plank 2×30 s. B: Leg curl 2×10 · Pulldown 2×10 · Bench 2×8 · Curls 2×10 · Pushdown 2×12. Keep protein high, 8k steps, 7 h sleep; resume the full split next week."},
    {"title": "Travel / fest / family day", "body": "Keep protein at target+, walk 15 min, and do 15 min of curls, push-ups and lateral raises if you can. One off-plan day never matters — the next meal and next session do."},
    {"title": "The 10-minute rule & never miss twice", "body": "On a low-motivation day, commit only to walking in, warming up and doing the first 2 exercises. If you still feel awful, leave — that counts as a win. Missed a session? Next one within 48 hours. No 'restart Monday'."},
    {"title": "Sleep outranks morning walks", "body": "A 5:15am walk only happens if you were in bed by 10:15pm the night before. Sleep 7–8 h; phone out of reach by 10:15pm; lights out 10:45pm (10:15pm on walk mornings)."},
    {"title": "80/20 & diet breaks", "body": "Keep 1–2 flexible meals a week — enjoy them and return to plan at the next meal, no compensatory starving. Planned diet break: Week 7, 5–7 days at maintenance, protein unchanged. Higher-carb refeed day (~+400 kcal, mostly carbs) every 2 weeks if gym performance dips."},
    {"title": "Recovery flags", "body": "Normal: mild soreness 1–2 days, evening energy dip. Flag: sharp joint pain, no morning energy for 3+ days, resting heart rate up, or lifts dropping for 2 weeks → deload or add ~150 kcal. Hydrate 3–3.5 L/day."},
    {"title": "Glow-up checklist", "body": "Sleep 7–8 h & hydrate (less facial puffiness). AM: gentle cleanser → moisturizer → SPF 30–50. PM: cleanse → moisturizer; salicylic acid 2% 2–3 nights/week if oily/acne-prone. Haircut: volume on top, clean tapered sides; clean-shaven or neatly defined neckline. Posture: chin tucks 10–15 × 2 daily; face pulls/rows in the plan. Skip mewing/jaw devices; visible jawline comes from leanness + genetics."},
    {"title": "Vegetarian watch-list", "body": "Protein at every feed (30–45 g, 4–5×/day). B12: check your multivitamin; vitamin D3: test/supplement per doctor; omega-3: walnuts/flax/chia or algal oil; iron: dal/rajma/chole + vitamin C away from tea. Creatine 3–5 g daily; whey 1 scoop/day; skip BCAAs, fat burners and pre-workout powders (black coffee 30–45 min before is fine, last caffeine by 2pm)."},
]


def program_status(conn: sqlite3.Connection, user_id: int, day: str | None = None) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM programs WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        return None
    profile = h.get_profile(conn, user_id)
    cal = float(profile.get("target_calories") or 2200)
    prot = float(profile.get("protein_target_g") or 160)
    phases = _phases(cal, prot)
    today = date.fromisoformat(day) if day else date.fromisoformat(h.today_iso())
    start = date.fromisoformat(row["start_date"])
    elapsed = (today - start).days
    week = elapsed // 7 + 1 if elapsed >= 0 else 0
    block_weeks = int(row["block_weeks"] or 12)
    phase = next((p for p in phases if p["week_start"] <= week <= p["week_end"]), None)
    if phase is None:
        if week < 1:
            phase = {
                "key": "upcoming", "label": "Starts soon", "week_start": 1, "week_end": 1,
                "training": "Baseline week — log your starting weight, waist, arm tape and photos.",
                "food_cardio": f"Practise logging; steady ~{round(cal)} kcal & {round(prot)} g protein.",
                "checkpoint": f"Program starts {start.isoformat()}.",
            }
        else:
            phase = {
                "key": "next_block", "label": "Next block", "week_start": 29, "week_end": 999,
                "training": "Deload, then repeat a build wave or start a 4–6 week mini-cut if body fat is >15–16%.",
                "food_cardio": "Maintenance 1–2 weeks, then adjust from the 2-week weight trend.",
                "checkpoint": "Full photos + arm tape + waist comparison before deciding.",
            }
    is_deload = phase["key"] in ("deload_1", "deload_2", "grow_decide")
    is_diet_break = week == 7
    if week < 1:
        progress = 0.0
    else:
        progress = round(min(1.0, max(0.0, week / block_weeks)) * 100, 1)
    guide = [phase["training"], phase["food_cardio"], phase["checkpoint"]]
    if is_deload:
        guide.insert(0, "Deload week: same exercises, 2 sets each, ~20% lighter — recover, don't chase PRs.")
    if is_diet_break:
        guide.insert(0, f"Diet break week: 5–7 days at maintenance (~{round(cal + 450, -1)} kcal), protein stays {round(prot)} g.")
    return {
        "name": row["name"],
        "start_date": row["start_date"],
        "block_weeks": block_weeks,
        "week": week,
        "day_in_week": (elapsed % 7) + 1 if elapsed >= 0 else 0,
        "phase": phase,
        "is_deload": is_deload,
        "is_diet_break_week": is_diet_break,
        "progress_pct": progress,
        "guidance": guide,
        "phases": phases,
        "protocols": PROTOCOLS,
    }


def phase_calorie_adjustment(
    status: dict[str, Any] | None,
    adaptive_tdee: float | None,
    stored_cal: float | None,
) -> tuple[str, float | None]:
    """(mode, calories) for RECOMMENDATION consumers (insights/dashboard).

    Diet-break week -> adaptive TDEE (maintenance); grow_reverse ramps
    +100..150 kcal by week offset; grow accumulate/intensify/volume -> +250;
    grow_decide -> maintenance; otherwise keep the stored target.
    """
    stored = round(float(stored_cal)) if stored_cal is not None else None
    if not status:
        return ("maintenance", stored)
    phase = status.get("phase") or {}
    key = str(phase.get("key") or phase) if isinstance(phase, dict) else str(phase)
    try:
        week = int(status.get("week") or (phase.get("week_start") if isinstance(phase, dict) else 0) or 0)
    except (TypeError, ValueError):
        week = 0
    if status.get("is_diet_break_week"):
        return ("diet_break", round(float(adaptive_tdee)) if adaptive_tdee is not None else stored)
    if adaptive_tdee is None:
        return (key or "maintenance", stored)
    ad = float(adaptive_tdee)
    if key == "grow_reverse":
        return (key, round(ad + min(150.0, 100.0 + 50.0 * max(0, week - 13))))
    if key in ("grow_accumulate", "grow_intensify", "grow_volume"):
        return (key, round(ad + 250))
    if key == "grow_decide":
        return (key, round(ad))
    return (key or "maintenance", stored if stored is not None else round(ad))
