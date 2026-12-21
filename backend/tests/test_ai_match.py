"""AI food matcher: catalog resolution must not hijack on half-overlaps."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

# Must set the data dir BEFORE importing any app module, or app.config caches
# the host default DB and test_api's fresh-DB assumption breaks.
_TMP = tempfile.mkdtemp(prefix="soma-aimatch-")
os.environ.setdefault("SOMA_DATA_DIR", _TMP)
os.environ.setdefault("SOMA_DISABLE_SCHEDULER", "1")
os.environ.setdefault("SOMA_VAULT", _TMP)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.routers.ai import _match_food  # noqa: E402


def _food(name, category="drinks"):
    return {"name": name, "category": category, "kcal": 100, "protein": 1, "carbs": 1,
            "fat": 1, "fiber": 0, "serving_name": "1 unit", "serving_g": 100}


FOODS = [
    _food("Soya milk (unsweetened)"),
    _food("Milk (toned)"),
    _food("Black coffee (no sugar)"),
    _food("Milk coffee (sugarless)"),
    _food("Bisibele bath (cooked)", "dishes"),
    _food("Hide and Seek creme biscuit", "snacks"),
    _food("Cracker (sugar-free)", "snacks"),
    _food("White rice (cooked)", "dishes"),
    _food("Idli (steamed)", "dishes"),
    _food("Egg (boiled)", "protein"),
]


def test_milk_coffee_matches_milk_coffee_not_soya_milk():
    m = _match_food(None, 1, "milk coffee (sugarless)", FOODS)
    assert m and m["name"] == "Milk coffee (sugarless)"


def test_half_overlap_without_containment_does_not_match():
    foods = [f for f in FOODS if f["name"] != "Milk coffee (sugarless)"]
    m = _match_food(None, 1, "milk coffee (sugarless)", foods)
    # falls back to the contained-token food (Milk), never soya milk
    assert m is None or m["name"] == "Milk (toned)"


def test_seed_entries_match_their_meal_phrases():
    assert _match_food(None, 1, "bisibele bath", FOODS)["name"].startswith("Bisibele bath")
    assert _match_food(None, 1, "hide and seek creme biscuit", FOODS)["name"].startswith("Hide and Seek")
    assert _match_food(None, 1, "cracker (sugar free)", FOODS)["name"].startswith("Cracker")
    assert _match_food(None, 1, "white rice", FOODS)["name"].startswith("White rice")


def test_plural_and_concatenated_spellings_match():
    assert _match_food(None, 1, "idlis", FOODS)["name"].startswith("Idli")
    assert _match_food(None, 1, "boiled eggs", FOODS)["name"].startswith("Egg")
    assert _match_food(None, 1, "bisibelebath", FOODS)["name"].startswith("Bisibele bath")
    assert _match_food(None, 1, "sugar free crackers", FOODS)["name"].startswith("Cracker")
