"""Foods, barcode lookup, recipes, food logging and nutrition summaries."""
from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from ..db import get_db
from ..security import current_user
from .helpers import get_profile, parse_date, today_iso

router = APIRouter(prefix="/api", tags=["nutrition"])

MEALS = ["breakfast", "lunch", "snack", "dinner", "pre_workout", "post_workout", "other"]
MEAL_ALIASES = {
    "breakfast": "breakfast", "lunch": "lunch", "snack": "snack", "snacks": "snack",
    "dinner": "dinner", "pre_workout": "pre_workout", "pre-workout": "pre_workout",
    "post_workout": "post_workout", "post-workout": "post_workout", "other": "other",
}


def _food_dict(row: Any) -> dict[str, Any]:
    return dict(row)


_FOOD_SELECT = """SELECT f.*, CASE WHEN ff.food_id IS NULL THEN 0 ELSE 1 END AS is_favorite
                  FROM foods f LEFT JOIN food_favorites ff ON ff.food_id = f.id AND ff.user_id = ?"""


@router.get("/foods/search")
def search_foods(q: str = "", limit: int = 30, user: dict = Depends(current_user)) -> dict:
    limit = max(1, min(80, limit))
    q = q.strip()
    with get_db() as conn:
        if not q:
            rows = conn.execute(
                f"""{_FOOD_SELECT} WHERE f.user_id IS NULL OR f.user_id = ?
                   ORDER BY is_favorite DESC, CASE f.source WHEN 'seed' THEN 0 WHEN 'custom' THEN 1 ELSE 2 END, f.id
                   LIMIT ?""",
                (user["id"], user["id"], limit),
            ).fetchall()
            return {"foods": [_food_dict(r) for r in rows]}
        esc = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        like = f"%{esc}%"
        starts = f"{esc}%"
        rows = conn.execute(
            f"""{_FOOD_SELECT} WHERE (f.name LIKE ? ESCAPE '\\' OR COALESCE(f.brand,'') LIKE ? ESCAPE '\\')
                  AND (f.user_id IS NULL OR f.user_id = ?)
               ORDER BY is_favorite DESC,
                        CASE WHEN f.name LIKE ? ESCAPE '\\' THEN 0 WHEN f.name LIKE ? ESCAPE '\\' THEN 1 ELSE 2 END,
                        LENGTH(f.name), f.id
               LIMIT ?""",
            (user["id"], like, like, user["id"], starts, like, limit),
        ).fetchall()
    return {"foods": [_food_dict(r) for r in rows]}


@router.get("/foods/favorites")
def favorites(user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        rows = conn.execute(
            f"""{_FOOD_SELECT} WHERE ff.food_id IS NOT NULL AND (f.user_id IS NULL OR f.user_id = ?)
               ORDER BY f.name""",
            (user["id"], user["id"]),
        ).fetchall()
    return {"foods": [_food_dict(r) for r in rows]}


@router.post("/foods/{food_id}/favorite")
def toggle_favorite(food_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        row = conn.execute(
            "SELECT id FROM foods WHERE id = ? AND (user_id IS NULL OR user_id = ?)",
            (food_id, user["id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Food not found")
        fav = conn.execute(
            "SELECT 1 FROM food_favorites WHERE user_id = ? AND food_id = ?", (user["id"], food_id)
        ).fetchone()
        if fav:
            conn.execute("DELETE FROM food_favorites WHERE user_id = ? AND food_id = ?", (user["id"], food_id))
            new_val = 0
        else:
            conn.execute("INSERT OR IGNORE INTO food_favorites(user_id, food_id) VALUES (?, ?)", (user["id"], food_id))
            new_val = 1
    return {"id": food_id, "is_favorite": new_val}


class CustomFoodPayload(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    name: str
    brand: str | None = None
    category: str = "custom"
    serving_name: str = "100 g"
    serving_g: float = 100
    kcal: float = 0
    protein: float = 0
    carbs: float = 0
    fat: float = 0
    fiber: float = 0
    sugar: float = 0
    sodium: float = 0


@router.post("/foods/custom")
def create_custom_food(payload: CustomFoodPayload, user: dict = Depends(current_user)) -> dict:
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Name is required")
    if payload.serving_g <= 0:
        raise HTTPException(status_code=400, detail="serving_g must be positive")
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO foods(name, brand, category, serving_name, serving_g, kcal, protein, carbs, fat, fiber, sugar, sodium, source, user_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'custom', ?)""",
            (payload.name.strip(), payload.brand, payload.category, payload.serving_name, payload.serving_g,
             max(0, payload.kcal), max(0, payload.protein), max(0, payload.carbs), max(0, payload.fat),
             max(0, payload.fiber), max(0, payload.sugar), max(0, payload.sodium), user["id"]),
        )
        row = conn.execute("SELECT * FROM foods WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"food": _food_dict(row)}


@router.delete("/foods/{food_id}")
def delete_custom_food(food_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM foods WHERE id = ? AND user_id = ? AND source = 'custom'", (food_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Custom food not found")
        conn.execute("DELETE FROM foods WHERE id = ?", (food_id,))
    return {"ok": True}


def _num(v: Any, default: float = 0.0) -> float:
    try:
        if v is None:
            return default
        x = float(v)
        return x if x == x else default
    except (TypeError, ValueError):
        return default


@router.get("/foods/barcode/{code}")
def barcode_lookup(code: str, user: dict = Depends(current_user)) -> dict:
    code = code.strip()
    if not code or len(code) < 6:
        raise HTTPException(status_code=400, detail="Invalid barcode")
    with get_db() as conn:
        row = conn.execute("SELECT * FROM foods WHERE barcode = ?", (code,)).fetchone()
        if row:
            fav = conn.execute("SELECT 1 FROM food_favorites WHERE user_id = ? AND food_id = ?", (user["id"], row["id"])).fetchone()
            d = _food_dict(row); d["is_favorite"] = 1 if fav else 0
            return {"food": d, "cached": True}
    product = None
    try:
        with httpx.Client(timeout=10.0, headers={"User-Agent": "Soma/1.0 (personal body lab)"}) as client:
            resp = client.get(
                f"https://world.openfoodfacts.org/api/v2/product/{code}",
                params={"fields": "code,product_name,product_name_en,brands,nutriments,serving_size,serving_quantity,image_front_url"},
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("status") == 1 and data.get("product"):
                    product = data["product"]
    except (httpx.HTTPError, ValueError):
        raise HTTPException(status_code=503, detail="Open Food Facts is unreachable right now. Try again or add the food manually.")
    if not product:
        raise HTTPException(status_code=404, detail="Product not found on Open Food Facts. Add it as a custom food.")
    nutr = product.get("nutriments") or {}
    kcal = _num(nutr.get("energy-kcal_100g"))
    if not kcal and nutr.get("energy_100g"):
        kcal = _num(nutr.get("energy_100g")) / 4.184
    serving_g = _num(product.get("serving_quantity"), 100.0) or 100.0
    serving_name = product.get("serving_size") or f"{serving_g:g} g"
    name = (product.get("product_name_en") or product.get("product_name") or f"Product {code}").strip()[:160]
    brand = (product.get("brands") or "").split(",")[0].strip()[:100] or None
    sodium_g = _num(nutr.get("sodium_100g"))
    sodium_mg = sodium_g * 1000.0 if sodium_g else _num(nutr.get("salt_100g")) * 400.0
    with get_db() as conn:
        cur = conn.execute(
            """INSERT OR IGNORE INTO foods(name, brand, category, serving_name, serving_g, kcal, protein, carbs, fat,
               fiber, sugar, sodium, source, barcode)
               VALUES (?, ?, 'packaged', ?, ?, ?, ?, ?, ?, ?, ?, ?, 'off', ?)""",
            (name, brand, serving_name, serving_g, max(0, kcal), _num(nutr.get("proteins_100g")),
             _num(nutr.get("carbohydrates_100g")), _num(nutr.get("fat_100g")), _num(nutr.get("fiber_100g")),
             _num(nutr.get("sugars_100g")), sodium_mg, code),
        )
        row = conn.execute("SELECT * FROM foods WHERE barcode = ?", (code,)).fetchone()
    d = _food_dict(row); d["is_favorite"] = 0
    return {"food": d, "cached": False}


# ---------- recipes ----------
class RecipeItem(BaseModel):
    food_id: int
    quantity_g: float = Field(gt=0, le=5000)


class RecipePayload(BaseModel):
    name: str
    servings: float = Field(default=1, gt=0, le=50)
    serving_name: str = "1 serving"
    items: list[RecipeItem]


@router.get("/recipes")
def list_recipes(user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM recipes WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["items"] = json.loads(d["items"] or "[]")
        d["per_serving"] = {
            "kcal": round(d["kcal"] / d["servings"], 1),
            "protein": round(d["protein"] / d["servings"], 1),
            "carbs": round(d["carbs"] / d["servings"], 1),
            "fat": round(d["fat"] / d["servings"], 1),
            "fiber": round(d["fiber"] / d["servings"], 1),
            "servings": d["servings"],
        }
        out.append(d)
    return {"recipes": out}


@router.post("/recipes")
def create_recipe(payload: RecipePayload, user: dict = Depends(current_user)) -> dict:
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Recipe name required")
    if not payload.items:
        raise HTTPException(status_code=400, detail="Add at least one ingredient")
    with get_db() as conn:
        items_out = []
        totals = {"kcal": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0, "fiber": 0.0}
        for it in payload.items:
            f = conn.execute(
                "SELECT * FROM foods WHERE id = ? AND (user_id IS NULL OR user_id = ? OR source = 'off')",
                (it.food_id, user["id"]),
            ).fetchone()
            if not f:
                raise HTTPException(status_code=404, detail=f"Food {it.food_id} not found")
            factor = it.quantity_g / 100.0
            macros = {k: round(float(f[k] or 0) * factor, 2) for k in ("kcal", "protein", "carbs", "fat", "fiber")}
            for k in totals:
                totals[k] += macros[k]
            items_out.append({"food_id": f["id"], "name": f["name"], "quantity_g": it.quantity_g, **macros})
        cur = conn.execute(
            """INSERT INTO recipes(user_id, name, servings, serving_name, items, kcal, protein, carbs, fat, fiber)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user["id"], payload.name.strip(), payload.servings, payload.serving_name, json.dumps(items_out),
             totals["kcal"], totals["protein"], totals["carbs"], totals["fat"], totals["fiber"]),
        )
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (cur.lastrowid,)).fetchone()
    d = dict(row)
    d["items"] = items_out
    d["per_serving"] = {k: round(totals[k] / payload.servings, 1) for k in totals}
    return {"recipe": d}


@router.delete("/recipes/{recipe_id}")
def delete_recipe(recipe_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        conn.execute("DELETE FROM recipes WHERE id = ? AND user_id = ?", (recipe_id, user["id"]))
    return {"ok": True}


# ---------- food log ----------
class LogPayload(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    date: str | None = None
    meal: str = "snack"
    food_id: int | None = None
    recipe_id: int | None = None
    name: str | None = None
    quantity_g: float | None = None
    servings: float | None = None
    serving_label: str | None = None
    kcal: float | None = None
    protein: float | None = None
    carbs: float | None = None
    fat: float | None = None
    fiber: float | None = None
    sugar: float | None = None
    sodium: float | None = None


def _clean_meal(meal: str) -> str:
    return MEAL_ALIASES.get((meal or "").strip().lower(), "other")


def _build_entry(conn, uid: int, payload: LogPayload) -> dict:
    if payload.food_id:
        f = conn.execute(
            "SELECT * FROM foods WHERE id = ? AND (user_id IS NULL OR user_id = ? OR source = 'off')",
            (payload.food_id, uid),
        ).fetchone()
        if not f:
            raise HTTPException(status_code=404, detail="Food not found")
        qty = payload.quantity_g
        if qty is None:
            qty = (payload.servings if payload.servings is not None else 1.0) * float(f["serving_g"] or 100.0)
        if qty <= 0 or qty > 5000:
            raise HTTPException(status_code=400, detail="Quantity out of range")
        factor = qty / 100.0
        entry = {
            "name": f["name"],
            "quantity_g": round(qty, 1),
            "serving_label": payload.serving_label or f"{qty:g} g",
            "kcal": round(float(f["kcal"]) * factor, 1),
            "protein": round(float(f["protein"]) * factor, 1),
            "carbs": round(float(f["carbs"]) * factor, 1),
            "fat": round(float(f["fat"]) * factor, 1),
            "fiber": round(float(f["fiber"] or 0) * factor, 1),
            "sugar": round(float(f["sugar"] or 0) * factor, 1),
            "sodium": round(float(f["sodium"] or 0) * factor, 1),
            "food_id": f["id"],
            "recipe_id": None,
        }
        label = f"{qty:g} g"
        if abs(qty - float(f["serving_g"] or 100)) < 0.01 and f["serving_name"]:
            label = f["serving_name"]
        entry["serving_label"] = payload.serving_label or label
        return entry
    if payload.recipe_id:
        r = conn.execute("SELECT * FROM recipes WHERE id = ? AND user_id = ?", (payload.recipe_id, uid)).fetchone()
        if not r:
            raise HTTPException(status_code=404, detail="Recipe not found")
        count = payload.servings if payload.servings is not None else (payload.quantity_g or 1.0)
        if count <= 0 or count > 50:
            raise HTTPException(status_code=400, detail="Servings out of range")
        return {
            "name": r["name"],
            "quantity_g": round(float(count), 2),
            "serving_label": f"{count:g} × {r['serving_name']}",
            "kcal": round(float(r["kcal"]) / float(r["servings"]) * count, 1),
            "protein": round(float(r["protein"]) / float(r["servings"]) * count, 1),
            "carbs": round(float(r["carbs"]) / float(r["servings"]) * count, 1),
            "fat": round(float(r["fat"]) / float(r["servings"]) * count, 1),
            "fiber": round(float(r["fiber"] or 0) / float(r["servings"]) * count, 1),
            "sugar": 0.0,
            "sodium": 0.0,
            "food_id": None,
            "recipe_id": r["id"],
        }
    if not payload.name or not payload.name.strip():
        raise HTTPException(status_code=400, detail="Food name is required")
    if payload.kcal is None:
        raise HTTPException(status_code=400, detail="Calories are required for a quick entry")
    return {
        "name": payload.name.strip()[:160],
        "quantity_g": round(payload.quantity_g or 100.0, 1),
        "serving_label": payload.serving_label or "quick entry",
        "kcal": max(0, round(float(payload.kcal or 0), 1)),
        "protein": max(0, round(float(payload.protein or 0), 1)),
        "carbs": max(0, round(float(payload.carbs or 0), 1)),
        "fat": max(0, round(float(payload.fat or 0), 1)),
        "fiber": max(0, round(float(payload.fiber or 0), 1)),
        "sugar": max(0, round(float(payload.sugar or 0), 1)),
        "sodium": max(0, round(float(payload.sodium or 0), 1)),
        "food_id": None,
        "recipe_id": None,
    }


def _insert_entry(conn, uid: int, day: str, meal: str, entry: dict) -> dict:
    cur = conn.execute(
        """INSERT INTO food_logs(user_id, date, meal, food_id, recipe_id, name, quantity_g, serving_label, kcal, protein, carbs, fat, fiber, sugar, sodium)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (uid, day, meal, entry["food_id"], entry.get("recipe_id"), entry["name"], entry["quantity_g"], entry["serving_label"],
         entry["kcal"], entry["protein"], entry["carbs"], entry["fat"], entry["fiber"], entry["sugar"], entry["sodium"]),
    )
    row = conn.execute("SELECT * FROM food_logs WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


@router.post("/nutrition/log")
def log_food(payload: LogPayload, user: dict = Depends(current_user)) -> dict:
    day = parse_date(payload.date or today_iso())
    meal = _clean_meal(payload.meal)
    with get_db() as conn:
        entry = _build_entry(conn, user["id"], payload)
        row = _insert_entry(conn, user["id"], day, meal, entry)
    return {"entry": row}


class BatchItem(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    food_id: int | None = None
    recipe_id: int | None = None
    name: str | None = None
    quantity_g: float | None = None
    servings: float | None = None
    serving_label: str | None = None
    kcal: float | None = None
    protein: float | None = None
    carbs: float | None = None
    fat: float | None = None
    fiber: float | None = None
    sugar: float | None = None
    sodium: float | None = None


class BatchLogPayload(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    date: str | None = None
    meal: str = "snack"
    items: list[BatchItem]


@router.post("/nutrition/log-batch")
def log_batch(payload: BatchLogPayload, user: dict = Depends(current_user)) -> dict:
    day = parse_date(payload.date or today_iso())
    meal = _clean_meal(payload.meal)
    with get_db() as conn:
        n = 0
        for item in payload.items:
            entry = _build_entry(conn, user["id"], LogPayload(**item.model_dump()))
            _insert_entry(conn, user["id"], day, meal, entry)
            n += 1
    return {"logged": n}


class LogUpdatePayload(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    date: str | None = None
    meal: str | None = None
    quantity_g: float | None = None
    servings: float | None = None
    name: str | None = None
    kcal: float | None = None
    protein: float | None = None
    carbs: float | None = None
    fat: float | None = None
    fiber: float | None = None


@router.put("/nutrition/log/{entry_id}")
def update_log(entry_id: int, payload: LogUpdatePayload, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM food_logs WHERE id = ? AND user_id = ?", (entry_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Entry not found")
        old = dict(row)
        updates: dict[str, Any] = {}
        if payload.date:
            updates["date"] = parse_date(payload.date)
        if payload.meal:
            updates["meal"] = _clean_meal(payload.meal)
        if payload.name:
            updates["name"] = payload.name.strip()[:160]
        macro_keys = ("kcal", "protein", "carbs", "fat", "fiber")
        macro_provided = any(getattr(payload, k) is not None for k in macro_keys)
        label = str(old.get("serving_label") or "")
        is_recipe = bool(old.get("recipe_id")) or (old.get("food_id") is None and "×" in label)
        old_qty = float(old["quantity_g"] or 0)
        all_macro_keys = ("kcal", "protein", "carbs", "fat", "fiber", "sugar", "sodium")

        def ratio_scale(new_qty: float):
            if old_qty <= 0:
                raise HTTPException(status_code=400, detail="Quantity out of range")
            ratio = new_qty / old_qty
            for k in all_macro_keys:
                updates[k] = round(float(old[k] or 0) * ratio, 1)

        if is_recipe:
            servings = payload.servings if payload.servings is not None else payload.quantity_g
            if servings is not None:
                if servings <= 0 or servings > 50:
                    raise HTTPException(status_code=400, detail="Servings out of range")
                ratio_scale(float(servings))
                updates["quantity_g"] = round(float(servings), 2)
                suffix = label.split("×", 1)[1].strip() if "×" in label else "serving"
                updates["serving_label"] = f"{float(servings):g} × {suffix}"
        elif old.get("food_id"):
            food_row = conn.execute("SELECT * FROM foods WHERE id = ?", (old["food_id"],)).fetchone()
            if food_row and (macro_provided or payload.quantity_g is not None or payload.servings is not None):
                if payload.quantity_g is not None:
                    new_qty = float(payload.quantity_g)
                elif payload.servings is not None:
                    new_qty = float(payload.servings) * float(food_row["serving_g"] or 100.0)
                else:
                    new_qty = old_qty
                if new_qty <= 0 or new_qty > 5000:
                    raise HTTPException(status_code=400, detail="Quantity out of range")
                updates["quantity_g"] = round(new_qty, 1)
                updates["serving_label"] = f"{new_qty:g} g"
                if macro_provided:
                    factor = new_qty / 100.0
                    for k in all_macro_keys:
                        updates[k] = round(float(food_row[k] or 0) * factor, 1)
                else:
                    ratio_scale(new_qty)
            elif payload.quantity_g is not None or payload.servings is not None:
                new_qty = float(payload.quantity_g if payload.quantity_g is not None else payload.servings)
                if new_qty <= 0 or new_qty > 5000:
                    raise HTTPException(status_code=400, detail="Quantity out of range")
                ratio_scale(new_qty)
                updates["quantity_g"] = round(new_qty, 1)
                updates["serving_label"] = f"{new_qty:g} g"
        else:
            new_qty = payload.quantity_g if payload.quantity_g is not None else payload.servings
            if new_qty is not None:
                if float(new_qty) <= 0 or float(new_qty) > 5000:
                    raise HTTPException(status_code=400, detail="Quantity out of range")
                ratio_scale(float(new_qty))
                updates["quantity_g"] = round(float(new_qty), 1)
                updates["serving_label"] = f"{float(new_qty):g} g"
            elif macro_provided:
                for k in macro_keys:
                    if getattr(payload, k) is not None:
                        updates[k] = round(max(0.0, float(getattr(payload, k))), 1)
        if updates:
            cols = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(f"UPDATE food_logs SET {cols} WHERE id = ? AND user_id = ?", (*updates.values(), entry_id, user["id"]))
        new_row = conn.execute("SELECT * FROM food_logs WHERE id = ?", (entry_id,)).fetchone()
    return {"entry": dict(new_row)}


@router.delete("/nutrition/log/{entry_id}")
def delete_log(entry_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        conn.execute("DELETE FROM food_logs WHERE id = ? AND user_id = ?", (entry_id, user["id"]))
    return {"ok": True}


def _targets(profile: dict) -> dict:
    return {
        "calories": profile["target_calories"],
        "protein": profile["protein_target_g"],
        "carbs": profile["carb_target_g"],
        "fat": profile["fat_target_g"],
        "fiber": profile["fiber_target_g"],
        "water_ml": profile["water_target_ml"],
        "steps": profile["steps_target"],
    }


@router.get("/nutrition/day")
def day_view(date: str | None = None, user: dict = Depends(current_user)) -> dict:
    day = parse_date(date or today_iso())
    with get_db() as conn:
        profile = get_profile(conn, user["id"])
        rows = conn.execute(
            "SELECT * FROM food_logs WHERE user_id = ? AND date = ? ORDER BY id", (user["id"], day)
        ).fetchall()
        daily = conn.execute("SELECT water_ml, steps FROM daily_logs WHERE user_id = ? AND date = ?", (user["id"], day)).fetchone()
    entries = [dict(r) for r in rows]
    meals: dict[str, list[dict]] = {m: [] for m in MEALS}
    totals = {"kcal": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0, "fiber": 0.0, "sugar": 0.0, "sodium": 0.0}
    for e in entries:
        meals.setdefault(e["meal"], []).append(e)
        for k in totals:
            totals[k] += float(e[k] or 0)
    totals = {k: round(v, 1) for k, v in totals.items()}
    targets = _targets(profile)
    targets["water_ml"] = float(targets["water_ml"] or 3000)
    targets["steps"] = int(targets["steps"] or 9000)
    return {
        "date": day,
        "entries": entries,
        "meals": meals,
        "meal_order": MEALS,
        "totals": totals,
        "targets": targets,
        "water_ml": float(daily["water_ml"]) if daily and daily["water_ml"] else 0.0,
        "steps": daily["steps"] if daily else None,
    }


@router.get("/nutrition/summary")
def summary(days: int = 30, end: str | None = None, user: dict = Depends(current_user)) -> dict:
    days = max(1, min(365, days))
    end_day = parse_date(end or today_iso())
    end_d = date.fromisoformat(end_day)
    start_d = end_d - timedelta(days=days - 1)
    with get_db() as conn:
        profile = get_profile(conn, user["id"])
        rows = conn.execute(
            """SELECT date, SUM(kcal) AS kcal, SUM(protein) AS protein, SUM(carbs) AS carbs, SUM(fat) AS fat, SUM(fiber) AS fiber
               FROM food_logs WHERE user_id = ? AND date BETWEEN ? AND ? GROUP BY date ORDER BY date""",
            (user["id"], start_d.isoformat(), end_day),
        ).fetchall()
        water = conn.execute(
            "SELECT date, water_ml FROM daily_logs WHERE user_id = ? AND date BETWEEN ? AND ?",
            (user["id"], start_d.isoformat(), end_day),
        ).fetchall()
    by_date = {r["date"]: dict(r) for r in rows}
    water_by = {r["date"]: r["water_ml"] for r in water}
    series = []
    d = start_d
    while d <= end_d:
        ds = d.isoformat()
        r = by_date.get(ds, {})
        series.append(
            {
                "date": ds,
                "kcal": round(float(r.get("kcal") or 0), 1),
                "protein": round(float(r.get("protein") or 0), 1),
                "carbs": round(float(r.get("carbs") or 0), 1),
                "fat": round(float(r.get("fat") or 0), 1),
                "fiber": round(float(r.get("fiber") or 0), 1),
                "water_ml": water_by.get(ds),
                "logged": ds in by_date,
            }
        )
        d += timedelta(days=1)
    logged_days = len(by_date)
    avg_keys = ("kcal", "protein", "carbs", "fat", "fiber")
    averages = {
        k: round(sum(float(by_date[d].get(k) or 0) for d in by_date) / logged_days, 1) if logged_days else 0.0 for k in avg_keys
    }
    targets = _targets(profile)
    _pt = float(profile["protein_target_g"] or 0)
    protein_hit = sum(1 for r in rows if float(r["protein"] or 0) >= _pt * 0.995) if _pt > 0 else 0
    calorie_hit = sum(
        1 for r in rows
        if profile["target_calories"] and abs(float(r["kcal"] or 0) - float(profile["target_calories"])) <= float(profile["target_calories"]) * 0.1
    )
    return {
        "days": days,
        "end": end_day,
        "series": series,
        "averages": averages,
        "logged_days": logged_days,
        "protein_hit_days": protein_hit,
        "calorie_hit_days": calorie_hit,
        "targets": targets,
    }


# ---------- recents, usual meals, copy & quick logging ----------
def _recent_food_rows(conn, uid: int, limit: int = 40) -> list[dict[str, Any]]:
    rows = conn.execute(
        """SELECT fl.food_id, MAX(fl.date) AS last_date, COUNT(*) AS uses,
                  AVG(fl.quantity_g) AS avg_qty, COUNT(DISTINCT fl.date) AS days_used,
                  (SELECT meal FROM food_logs x WHERE x.user_id = fl.user_id AND x.food_id = fl.food_id
                   ORDER BY x.date DESC, x.id DESC LIMIT 1) AS usual_meal
           FROM food_logs fl WHERE fl.user_id = ? AND fl.food_id IS NOT NULL
           GROUP BY fl.food_id ORDER BY MAX(fl.id) DESC LIMIT ?""",
        (uid, limit),
    ).fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        f = conn.execute(
            "SELECT * FROM foods WHERE id = ? AND (user_id IS NULL OR user_id = ? OR source = 'off')",
            (r["food_id"], uid),
        ).fetchone()
        if not f:
            continue
        fd = dict(f)
        fd.update({
            "last_date": r["last_date"], "uses": r["uses"], "days_used": r["days_used"],
            "usual_meal": r["usual_meal"], "usual_quantity_g": round(float(r["avg_qty"] or fd["serving_g"] or 100), 1),
        })
        out.append(fd)
    return out


@router.get("/nutrition/recents")
def recents(user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        foods = _recent_food_rows(conn, user["id"], 16)
        # Frequent meal combinations from the last 30 days
        day_rows = conn.execute(
            "SELECT DISTINCT date FROM food_logs WHERE user_id = ? ORDER BY date DESC LIMIT 30", (user["id"],)
        ).fetchall()
        combos: dict[tuple[str, tuple], dict[str, Any]] = {}
        for dr in day_rows:
            entries = conn.execute(
                "SELECT meal, food_id, name, quantity_g, serving_label, kcal, protein, carbs, fat, fiber FROM food_logs WHERE user_id = ? AND date = ? ORDER BY id",
                (user["id"], dr["date"]),
            ).fetchall()
            by_meal: dict[str, list[dict]] = {}
            for e in entries:
                by_meal.setdefault(e["meal"], []).append(dict(e))
            for meal, items in by_meal.items():
                if not items:
                    continue
                sig = tuple(sorted((i["name"], round(float(i["quantity_g"] or 0))) for i in items))
                key = (meal, sig)
                if key not in combos:
                    combos[key] = {"meal": meal, "items": items, "count": 0, "last_date": dr["date"]}
                combos[key]["count"] += 1
        usuals = sorted(sorted(combos.values(), key=lambda c: c["last_date"], reverse=True), key=lambda c: -c["count"])[:6]
        for c in usuals:
            c["title"] = f"{c['meal'].replace('_', ' ').title()} · {c['items'][0]['name']}" + (f" +{len(c['items']) - 1}" if len(c["items"]) > 1 else "")
            c["totals"] = {k: round(sum(float(i.get(k) or 0) for i in c["items"]), 1) for k in ("kcal", "protein", "carbs", "fat", "fiber")}
        recent_dates = conn.execute(
            "SELECT DISTINCT date FROM food_logs WHERE user_id = ? ORDER BY date DESC LIMIT 2", (user["id"],)
        ).fetchall()
    return {"recents": foods, "usuals": usuals, "recent_dates": [r["date"] for r in recent_dates]}


class CopyMealPayload(BaseModel):
    from_date: str
    to_date: str | None = None
    meal: str | None = None


@router.post("/nutrition/copy")
def copy_meal(payload: CopyMealPayload, user: dict = Depends(current_user)) -> dict:
    from_day = parse_date(payload.from_date)
    to_day = parse_date(payload.to_date or today_iso())
    meal = _clean_meal(payload.meal) if payload.meal else None
    if from_day == to_day and not meal:
        raise HTTPException(status_code=400, detail="Choose a different day or a single meal to copy.")
    with get_db() as conn:
        if meal:
            rows = conn.execute(
                "SELECT * FROM food_logs WHERE user_id = ? AND date = ? AND meal = ? ORDER BY id",
                (user["id"], from_day, meal),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM food_logs WHERE user_id = ? AND date = ? ORDER BY id", (user["id"], from_day)
            ).fetchall()
        if not rows:
            raise HTTPException(status_code=404, detail="Nothing logged on that day/meal to copy.")
        copied = 0
        for r in rows:
            food_id = r["food_id"]
            if food_id and not conn.execute(
                "SELECT 1 FROM foods WHERE id = ? AND (user_id IS NULL OR user_id = ? OR source = 'off')",
                (food_id, user["id"]),
            ).fetchone():
                food_id = None
            conn.execute(
                """INSERT INTO food_logs(user_id, date, meal, food_id, recipe_id, name, quantity_g, serving_label, kcal, protein, carbs, fat, fiber, sugar, sodium)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (user["id"], to_day, r["meal"], food_id, r["recipe_id"] if "recipe_id" in r.keys() else None, r["name"], r["quantity_g"], r["serving_label"],
                 r["kcal"], r["protein"], r["carbs"], r["fat"], r["fiber"], r["sugar"], r["sodium"]),
            )
            copied += 1
    return {"copied": copied, "from_date": from_day, "to_date": to_day, "meal": meal}
