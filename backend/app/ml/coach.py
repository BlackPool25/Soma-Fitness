"""Deterministic coach insights from data (works without any LLM)."""
from __future__ import annotations

from typing import Any


def _fmt(x: Any, digits: int = 1, suffix: str = "") -> str:
    try:
        return f"{float(x):.{digits}f}{suffix}"
    except (TypeError, ValueError):
        return "-"


def build_insights(ctx: dict[str, Any]) -> list[dict[str, Any]]:
    """Turn a metrics digest into ranked, plain-English insights.

    ctx keys: trend (tdee estimate dict), nutrition (7d averages vs targets),
    training (sessions_last_7d, target_sessions, volume_by_muscle, plateau_exercises),
    body (weight, goal_weight, rate, forecast_end, bodyfat), sleep_avg, steps_avg,
    protein_avg, protein_target, calories_avg, calorie_target, readiness, adherence.
    """
    out: list[dict[str, Any]] = []

    def add(tone: str, title: str, body: str, metric: str = "") -> None:
        out.append({"tone": tone, "title": title, "body": body, "metric": metric})

    trend = ctx.get("trend") or {}
    conf = trend.get("confidence", "calibrating")
    rate = trend.get("rate_kg_wk")
    if conf == "calibrating":
        add(
            "info",
            "Calibrating your engine",
            "Log a morning weigh-in most days and food for 7+ days so the adaptive TDEE model can learn your true maintenance.",
            "calibrating",
        )
    elif rate is not None:
        _gr = ctx.get("goal_rate_kg_wk", ctx.get("goal_rate"))
        try:
            goal_rate = float(_gr) if _gr is not None else None
        except (TypeError, ValueError):
            goal_rate = None
        gaining = goal_rate is not None and goal_rate < 0  # negative = gain pace (app convention)
        if gaining and rate > 0.6:
            add(
                "warn",
                "Gaining faster than a lean bulk",
                f"Your trend gained {_fmt(rate, 2)} kg/week while aiming to gain. That pace likely adds more fat than lean tissue — trim the surplus by ~100-150 kcal and recheck the 2-week trend.",
                f"{_fmt(rate, 2)} kg/wk",
            )
        elif gaining and rate > 0:
            add(
                "good",
                "Lean gain on track",
                f"Your trend gained {_fmt(rate, 2)} kg/week, in line with a slow lean-gain pace. Hold calories and protein steady and keep progressing loads.",
                f"{_fmt(rate, 2)} kg/wk",
            )
        elif gaining and rate < -0.15:
            add(
                "warn",
                "Losing while aiming to gain",
                f"Your trend is {_fmt(rate, 2)} kg/week — the scale is falling despite a gain goal. Add ~150-250 kcal (carbs around training) and check protein adherence.",
                f"{_fmt(rate, 2)} kg/wk",
            )
        elif gaining:
            add(
                "info",
                "Scale flat on a gain goal",
                f"Trend is flat ({_fmt(rate, 2)} kg/week) while aiming to gain. If lifts and waist/arm measurements are improving this may be recomp; otherwise add ~100-150 kcal for 2 weeks.",
                f"{_fmt(rate, 2)} kg/wk",
            )
        elif rate > 0.25:
            add(
                "info",
                "Trend is creeping up",
                f"Your trend gained {_fmt(rate, 2)} kg/week. If the goal is a cut, tighten portions; if it is a lean bulk, keep it slow.",
                f"{_fmt(rate, 2)} kg/wk",
            )
        elif -1.05 <= rate <= -0.35:
            add(
                "good",
                "Fat loss is in the sweet spot",
                f"Your trend is moving {_fmt(rate, 2)} kg/week. That is the 0.4-0.8 kg/wk zone where fat comes off without muscle loss.",
                f"{_fmt(rate, 2)} kg/wk",
            )
        elif -0.35 < rate < -0.15:
            add(
                "info",
                "Loss is slower than ideal",
                f"Your trend is {_fmt(rate, 2)} kg/week — losing, but below the 0.4-0.8 kg/wk sweet spot. Check logging accuracy, then add steps or trim 100-150 kcal (keep protein fixed).",
                f"{_fmt(rate, 2)} kg/wk",
            )
        elif rate > -0.15 and conf != "calibrating":
            waist = ctx.get("waist_change_cm")
            strength = ctx.get("strength_improving")
            if (waist is not None and waist <= -0.5) or strength:
                parts = []
                if waist is not None and waist <= -0.5:
                    parts.append(f"waist down {abs(float(waist)):.1f} cm")
                if strength:
                    parts.append("lifts trending up")
                add(
                    "good",
                    "Recomposition working — scale is flat",
                    f"Trend is flat ({_fmt(rate, 2)} kg/wk) but {' and '.join(parts)}. Fat loss and muscle gain are offsetting on the scale. Change nothing — do not cut calories.",
                    f"{_fmt(rate, 2)} kg/wk",
                )
            else:
                add(
                    "warn",
                    "Scale trend is flat",
                    "Fix order: sleep → logging accuracy → +1,500 steps or a 20-min incline walk → only then trim 100–150 kcal (keep protein fixed). Call a plateau only after 3 flat weeks with waist and lifts unchanged.",
                    f"{_fmt(rate, 2)} kg/wk",
                )
        elif rate < -1.05:
            add(
                "warn",
                "Losing faster than planned",
                "Trend is dropping faster than 1 kg/week. Add ~150-200 kcal (carbs around training) to protect strength and sleep.",
                f"{_fmt(rate, 2)} kg/wk",
            )

    p_avg = ctx.get("protein_avg")
    p_tgt = ctx.get("protein_target")
    if p_avg is not None and p_tgt:
        ratio = p_avg / p_tgt if p_tgt else 0
        if ratio >= 0.97:
            add("good", "Protein target locked", f"You averaged {_fmt(p_avg, 0, ' g')} protein/day over 7 days (target {_fmt(p_tgt, 0, ' g')}).", f"{_fmt(p_avg, 0)} g")
        elif ratio >= 0.8:
            add("warn", "Protein is close", f"7-day average {_fmt(p_avg, 0, ' g')} vs target {_fmt(p_tgt, 0, ' g')}. Add one scoop whey or 100 g soya/paneer to close the gap.", f"{_fmt(p_avg, 0)} g")
        else:
            add("warn", "Protein is slipping", f"7-day average {_fmt(p_avg, 0, ' g')} vs {_fmt(p_tgt, 0, ' g')} target. Protein is the lever that keeps muscle while you cut.", f"{_fmt(p_avg, 0)} g")

    c_avg = ctx.get("calories_avg")
    c_tgt = ctx.get("calorie_target")
    if c_avg is not None and c_tgt:
        diff = c_avg - c_tgt
        if abs(diff) <= c_tgt * 0.07:
            add("good", "Calories on target", f"7-day average {_fmt(c_avg, 0, ' kcal')} vs plan {_fmt(c_tgt, 0, ' kcal')}.", f"{_fmt(c_avg, 0)} kcal")
        elif diff > 0:
            add("warn", "Calories above plan", f"7-day average is {_fmt(diff, 0, ' kcal')} above your {_fmt(c_tgt, 0, ' kcal')} target. Usually sneaks in via oil, paneer fat or outside snacks.", f"+{_fmt(diff, 0)} kcal")
        else:
            add("info", "Eating under plan", f"7-day average is {_fmt(abs(diff), 0, ' kcal')} below target. Avoid going too low — it blunts recovery and training output.", f"{_fmt(diff, 0)} kcal")

    sessions = ctx.get("sessions_last_7d")
    target_sessions = ctx.get("target_sessions", 5)
    if sessions is not None:
        if sessions >= target_sessions:
            add("good", "Training consistency", f"{sessions}/{target_sessions} sessions done this week. This is the streak that drives the recomposition.", f"{sessions}/{target_sessions}")
        elif sessions >= target_sessions - 1:
            add("info", "Almost a full week", f"{sessions}/{target_sessions} sessions done. One more session closes the week.", f"{sessions}/{target_sessions}")
        else:
            add("warn", "Training volume is light", f"Only {sessions}/{target_sessions} sessions in the last 7 days. Use the 10-minute rule: walk in, do 2 exercises, count it.", f"{sessions}/{target_sessions}")

    for ex in (ctx.get("plateau_exercises") or [])[:3]:
        add(
            "warn",
            f"Plateau: {ex.get('name')}",
            f"No e1RM progress for 3+ weeks (best {_fmt(ex.get('e1rm_best'), 1, ' kg')}, slope {_fmt(ex.get('slope_kg_wk'), 2, ' kg/wk')}). Switch rep range or variation for 4 weeks, check sleep and calories, or deload.",
            "plateau",
        )

    sl = ctx.get("sleep_avg")
    if sl is not None:
        if sl >= 7.0:
            add("good", "Sleep is supporting recovery", f"7-day average {_fmt(sl, 1, ' h')}. Keep the phone away from the bed.", f"{_fmt(sl, 1)} h")
        else:
            add("warn", "Sleep debt is limiting gains", f"7-day average {_fmt(sl, 1, ' h')} (target 7.5 h). In a deficit, short sleep increases lean-mass loss and next-day hunger.", f"{_fmt(sl, 1)} h")

    steps = ctx.get("steps_avg")
    if steps is not None:
        if steps >= 8500:
            add("good", "NEAT is doing the work", f"7-day average {_fmt(steps, 0)} steps/day. Daily movement burns fat without eating into recovery.", f"{_fmt(steps, 0)}")
        else:
            add("info", "Steps have easy upside", f"7-day average {_fmt(steps, 0)} steps/day (target 9,000). A 10-minute walk after lunch and dinner adds ~1,500-2,000.", f"{_fmt(steps, 0)}")

    rd = ctx.get("readiness") or {}
    if rd.get("score") is not None and rd["score"] < 55:
        add("warn", "Readiness is low today", rd.get("advice", "Reduce volume or take a walk day."), str(rd.get("score")))

    bf = (ctx.get("body") or {}).get("bodyfat_pct")
    goal = ctx.get("goal_weight_kg")
    weight = (ctx.get("body") or {}).get("weight_kg")
    if bf and weight and goal:
        add(
            "info",
            "Reality check",
            f"Latest weight {_fmt(weight, 1, ' kg')}, estimated body fat {_fmt(bf, 1, '%')}. Review photos and waist every 2 weeks — the mirror and the log budget tell the truth before the scale does.",
            f"{_fmt(bf, 1)}%",
        )

    if not out:
        add("info", "Start logging", "Add your weight, a meal and a workout to unlock personalised insights.", "")
    out.sort(key=lambda x: {"warn": 0, "good": 1, "info": 2}.get(x["tone"], 3))
    return out
