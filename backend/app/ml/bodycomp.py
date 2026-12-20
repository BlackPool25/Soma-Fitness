"""Body composition estimation (US Navy method) and derived indices."""
from __future__ import annotations

from typing import Any

import math


def navy_bodyfat_male(waist_cm: float, neck_cm: float, height_cm: float) -> float | None:
    try:
        if waist_cm <= neck_cm or height_cm <= 0:
            return None
        val = 495.0 / (1.0324 - 0.19077 * math.log10(waist_cm - neck_cm) + 0.15456 * math.log10(height_cm)) - 450.0
        return round(float(max(3.0, min(60.0, val))), 1)
    except (ValueError, ZeroDivisionError):
        return None


def navy_bodyfat_female(waist_cm: float, hip_cm: float, neck_cm: float, height_cm: float) -> float | None:
    try:
        if (waist_cm + hip_cm) <= neck_cm or height_cm <= 0:
            return None
        val = 495.0 / (1.29579 - 0.35004 * math.log10(waist_cm + hip_cm - neck_cm) + 0.22100 * math.log10(height_cm)) - 450.0
        return round(float(max(8.0, min(65.0, val))), 1)
    except (ValueError, ZeroDivisionError):
        return None


def body_composition(
    weight_kg: float | None,
    height_cm: float,
    waist_cm: float | None,
    neck_cm: float | None,
    hip_cm: float | None = None,
    sex: str = "male",
    age: int = 20,
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "bmi": None,
        "bodyfat_pct": None,
        "lean_mass_kg": None,
        "fat_mass_kg": None,
        "ffmi": None,
        "category": None,
        "method": "navy",
    }
    if weight_kg and height_cm:
        h_m = height_cm / 100.0
        bmi = weight_kg / (h_m * h_m)
        out["bmi"] = round(bmi, 1)
    bf = None
    if waist_cm and neck_cm and height_cm:
        bf = navy_bodyfat_male(waist_cm, neck_cm, height_cm) if sex == "male" else None
        if sex != "male" and hip_cm:
            bf = navy_bodyfat_female(waist_cm, hip_cm, neck_cm, height_cm)
    if bf is None and weight_kg and height_cm:
        # Deurenberg BMI-based fallback when tape measurements are missing
        bmi = weight_kg / ((height_cm / 100.0) ** 2)
        est = 1.20 * bmi + 0.23 * age - 10.8 * (1 if sex == "male" else 0) - 5.4
        bf = round(float(max(5.0, min(50.0, est))), 1)
        out["method"] = "deurenberg_fallback"
    if bf is not None:
        out["bodyfat_pct"] = bf
        margin = 3.5 if out.get("method") == "navy" else 5.5
        out["bodyfat_range"] = [round(max(3.0, bf - margin), 1), round(min(60.0, bf + margin), 1)]
        out["method_label"] = "US Navy tape" if out.get("method") == "navy" else "BMI estimate (Deurenberg)"
        out["fallback"] = out.get("method") != "navy"
        if weight_kg:
            fat_mass = weight_kg * bf / 100.0
            lean = weight_kg - fat_mass
            out["fat_mass_kg"] = round(fat_mass, 1)
            out["lean_mass_kg"] = round(lean, 1)
            if height_cm:
                out["ffmi"] = round(lean / ((height_cm / 100.0) ** 2), 1)
    bmi = out["bmi"]
    if bmi is not None:
        if bmi < 18.5:
            out["category"] = "underweight"
        elif bmi < 25:
            out["category"] = "normal"
        elif bmi < 30:
            out["category"] = "overweight"
        else:
            out["category"] = "obese"
    return out
