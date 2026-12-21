"""AI food matcher: embedding-semantic primary, token fallback. No network in tests."""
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

from app.routers.ai import _match_food, _off_product_to_entry  # noqa: E402

NO_EMBED = lambda texts: None  # noqa: E731 - force token fallback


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


def _fake_embed(mapping):
    def fn(texts):
        out = []
        for i, t in enumerate(texts):
            out.append(mapping.get(t, [0.01 * (i + 1)] * 6))
        return out
    return fn


def test_milk_coffee_matches_milk_coffee_not_soya_milk():
    embed = _fake_embed({
        "milk coffee": [1.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "Milk coffee (sugarless)": [0.98, 0.1, 0.0, 0.0, 0.0, 0.0],
        "Soya milk (unsweetened)": [0.6, 0.8, 0.0, 0.0, 0.0, 0.0],
    })
    m = _match_food(None, 1, "milk coffee (sugarless)", FOODS, embed_fn=embed)
    assert m and m["name"] == "Milk coffee (sugarless)"


def test_half_overlap_without_containment_does_not_match():
    foods = [f for f in FOODS if f["name"] != "Milk coffee (sugarless)"]
    # token-only fallback: contained-token food (Milk) or nothing — never soya milk
    m = _match_food(None, 1, "milk coffee (sugarless)", foods, embed_fn=NO_EMBED)
    assert m is None or m["name"] == "Milk (toned)"


def test_seed_entries_match_their_meal_phrases():
    kw = {"embed_fn": NO_EMBED}
    assert _match_food(None, 1, "bisibele bath", FOODS, **kw)["name"].startswith("Bisibele bath")
    assert _match_food(None, 1, "hide and seek creme biscuit", FOODS, **kw)["name"].startswith("Hide and Seek")
    assert _match_food(None, 1, "white rice", FOODS, **kw)["name"].startswith("White rice")


def test_plural_and_concatenated_spellings_match_via_embeddings():
    embed = _fake_embed({
        "idlis": [0.0, 1.0, 0.0, 0.0, 0.0, 0.0],
        "Idli (steamed)": [0.1, 0.99, 0.0, 0.0, 0.0, 0.0],
        "boiled eggs": [0.0, 0.0, 1.0, 0.0, 0.0, 0.0],
        "Egg (boiled)": [0.0, 0.1, 0.99, 0.0, 0.0, 0.0],
        "sugar free crackers": [0.0, 0.0, 0.0, 1.0, 0.0, 0.0],
        "Cracker (sugar-free)": [0.0, 0.0, 0.1, 0.99, 0.0, 0.0],
    })
    assert _match_food(None, 1, "idlis", FOODS, embed_fn=embed)["name"].startswith("Idli")
    assert _match_food(None, 1, "boiled eggs", FOODS, embed_fn=embed)["name"].startswith("Egg")
    assert _match_food(None, 1, "sugar free crackers", FOODS, embed_fn=embed)["name"].startswith("Cracker")
    # concatenated spelling still resolves (exact-concat path / embeddings)
    assert _match_food(None, 1, "bisibelebath", FOODS, embed_fn=embed)["name"].startswith("Bisibele bath")


def test_seed_catalog_is_large_and_covers_recipes():
    from app.services.foods_seed import FOODS
    assert len(FOODS) > 1500
    names = {f[0].lower() for f in FOODS}
    assert any("bisibele bath" in n for n in names)
    assert any("curd rice" in n for n in names)


def test_off_product_conversion_kcal_and_kj():
    e = _off_product_to_entry({"product_name": "Chutney", "brands": "Acme",
                               "nutriments": {"energy-kcal_100g": 120, "proteins_100g": 3,
                                              "carbohydrates_100g": 20, "fat_100g": 4, "sodium_100g": 0.4}})
    assert e and e["kcal"] == 120.0 and e["protein"] == 3.0 and e["sodium"] == 400.0 and e["brand"] == "Acme"
    e2 = _off_product_to_entry({"product_name_en": "Soup", "nutriments": {"energy_100g": 418.4}})
    assert e2 and e2["kcal"] == 100.0
    assert _off_product_to_entry({"product_name": "Water", "nutriments": {}}) is None
