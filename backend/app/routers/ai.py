"""Local AI endpoints: natural-language / photo meal parsing and LLM coach digest."""
from __future__ import annotations

import base64
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from typing import Any, Callable

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .. import config
from ..db import get_db
from ..security import current_user
from ..services import llm
from .helpers import parse_date, today_iso
from .insights import coach_material

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.get("/status")
async def ai_status(user: dict = Depends(current_user)) -> dict:
    return await llm.ollama_status()


def _tokens(s: str) -> set[str]:
    # Plain word tokens only — semantic (plural/synonym/spelling) matching is
    # the embedding pass's job, not regex rules.
    return {t for t in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(t) > 1}


_EMBED_CACHE: dict[str, list[float]] = {}


def _embed_texts(texts: list[str], embed_fn: Callable[[list[str]], Any] | None = None) -> list[list[float]] | None:
    """Embed texts via Ollama (bge-m3 by default), cached per text. None if unavailable."""
    if embed_fn is not None:
        try:
            vecs = embed_fn(texts)
            return [list(v) for v in vecs] if vecs and len(vecs) == len(texts) else None
        except Exception:
            return None
    missing = [t for t in texts if f"{config.OLLAMA_EMBED_MODEL}:{t}" not in _EMBED_CACHE]
    if missing:
        try:
            with httpx.Client(timeout=20.0) as client:
                r = client.post(f"{config.OLLAMA_URL}/api/embed",
                                json={"model": config.OLLAMA_EMBED_MODEL, "input": missing})
                r.raise_for_status()
            for t, v in zip(missing, r.json().get("embeddings") or []):
                _EMBED_CACHE[f"{config.OLLAMA_EMBED_MODEL}:{t}"] = [float(x) for x in v]
        except Exception:
            return None
    out = [_EMBED_CACHE.get(f"{config.OLLAMA_EMBED_MODEL}:{t}") for t in texts]
    return out if all(v is not None for v in out) else None


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def _match_food(conn, uid: int, name: str, foods: list[dict] | None = None,
                embed_fn: Callable[[list[str]], Any] | None = None) -> dict | None:
    n = (name or "").strip().lower()
    n = re.sub(r"[\(\[].*?[\)\]]", "", n).strip()
    if not n:
        return None
    if foods is None:
        rows = conn.execute(
            "SELECT * FROM foods WHERE (user_id IS NULL OR user_id = ? OR source = 'off')", (uid,)
        ).fetchall()
        foods = [dict(r) for r in rows]
    q_tokens = _tokens(n)
    cooked_intent = bool(q_tokens & {"dal", "dhal", "rice", "chawal", "roti", "chapati", "sabzi", "sabji", "curry", "pulao", "khichdi", "biryani", "bhurji"})
    best = None
    best_score = 0.0
    for f in foods:
        fname = f["name"].lower()
        base = re.sub(r"[\(\[].*?[\)\]]", "", fname).strip()
        if base == n or fname == n:
            return f
        # concatenated spelling, e.g. "bisibelebath" vs "bisibele bath"
        if "".join(re.findall(r"[a-z0-9]+", n)) == "".join(re.findall(r"[a-z0-9]+", base)):
            return f
        ft = _tokens(base)
        if not ft or not q_tokens:
            continue
        # Score against both the stripped base name and the full catalog name
        # (parenthetical qualifiers like "(sugar-free)" are real tokens too).
        score = 0.0
        for cand in (ft, _tokens(fname)):
            if not cand:
                continue
            inter_c = len(q_tokens & cand)
            if not inter_c:
                continue
            s = inter_c / max(len(q_tokens), len(cand))
            if cand <= q_tokens or q_tokens <= cand:
                s += 0.15  # one side fully contained (e.g. "rice" in "white rice", "milk" in "milk coffee")
            score = max(score, s)
        if not score:
            continue
        if n in fname or n in base:
            score += 0.35
        elif len(q_tokens) == 1 and base in n:
            score += 0.12
        is_dry = "dry" in fname or "raw" in fname
        if f.get("category") == "dishes":
            score += 0.18
        if is_dry and "dry" not in n and "raw" not in n:
            score -= 0.15
        if cooked_intent:
            if f.get("category") == "dishes":
                score += 0.45
            if is_dry:
                score -= 0.25
        if score > best_score:
            best_score = score
            best = f
    # Semantic pass (embeddings): meaning-based match, preferred when confident.
    # Requires a clear winner — high cosine and a margin over the runner-up —
    # so related-but-wrong foods (milk coffee vs soya milk) can't hijack.
    vecs = _embed_texts([n] + [str(f["name"]) for f in foods], embed_fn)
    if vecs:
        sims = sorted((_cosine(vecs[0], v), i) for i, v in enumerate(vecs[1:]))
        top_cos, top_i = sims[-1]
        second_cos = sims[-2][0] if len(sims) > 1 else 0.0
        if top_cos >= 0.60 and (top_cos - second_cos >= 0.03 or top_cos >= 0.85):
            # Near-duplicate cluster (seed vs OFF-cached variants of the same
            # food): prefer your own / verified seed entries over OFF rows.
            cluster = [(c, i) for c, i in sims if c >= top_cos - 0.03]
            def _rank(ci) -> tuple[int, float]:
                f = foods[ci[1]]
                tier = 0 if f.get("user_id") is not None else (1 if f.get("source") == "seed" else 2)
                return (tier, -ci[0])
            top_i = min(cluster, key=_rank)[1]
            return foods[top_i]
    # Token fallback (embeddings unavailable): strictly above 0.5, so a bare
    # half-overlap (1 of 2 tokens, neither side contained) cannot match.
    return best if best_score > 0.5 else None


def _off_product_to_entry(product: dict[str, Any]) -> dict[str, Any] | None:
    """Normalize an Open Food Facts product to per-100g macros (None if no energy data)."""
    nutr = product.get("nutriments") or {}

    def num(k: str) -> float:
        try:
            v = float(nutr.get(k) or 0)
            return v if math.isfinite(v) and v > 0 else 0.0
        except (TypeError, ValueError):
            return 0.0

    kcal = num("energy-kcal_100g") or (num("energy_100g") / 4.184 if num("energy_100g") else 0.0)
    if not kcal:
        return None
    sodium_g = num("sodium_100g")
    return {
        "name": (product.get("product_name_en") or product.get("product_name") or "").strip()[:160],
        "brand": (product.get("brands") or "").split(",")[0].strip()[:100] or None,
        "kcal": round(kcal, 1), "protein": num("proteins_100g"), "carbs": num("carbohydrates_100g"),
        "fat": num("fat_100g"), "fiber": num("fiber_100g"), "sugar": num("sugars_100g"),
        "sodium": sodium_g * 1000.0 if sodium_g else num("salt_100g") * 400.0,
    }


def _off_search(name: str) -> dict[str, Any] | None:
    """Search Open Food Facts by food name; first product with energy data wins."""
    try:
        with httpx.Client(timeout=8.0, headers={"User-Agent": "Soma/1.0 (personal body lab)"}) as client:
            r = client.get(
                "https://world.openfoodfacts.org/api/v2/search",
                params={"search_terms": name, "search_simple": 1, "action": "process", "json": True,
                        "page_size": 10, "fields": "product_name,product_name_en,brands,nutriments"},
            )
            r.raise_for_status()
        for prod in r.json().get("products") or []:
            entry = _off_product_to_entry(prod)
            if entry and entry["name"]:
                return entry
    except Exception:
        return None
    return None


def _try_off(conn, name: str, off_fn: Callable[[str], Any] | None = None) -> dict[str, Any] | None:
    try:
        entry = (off_fn or _off_search)(name)
    except Exception:
        return None
    if not entry or not entry.get("kcal"):
        return None
    if off_fn is None:
        # Relevance guard: OFF search's first hit can be an unrelated product
        # ("chutney" -> white cheese). Only trust it if it semantically matches.
        vecs = _embed_texts([name, entry["name"]])
        if vecs:
            if _cosine(vecs[0], vecs[1]) < 0.55:
                return None
        elif not (_tokens(name) & _tokens(entry["name"])):
            return None
    try:
        cur = conn.execute(
            """INSERT INTO foods(name, brand, category, serving_name, serving_g, kcal, protein, carbs, fat,
               fiber, sugar, sodium, source) VALUES (?, ?, 'packaged', '100 g', 100, ?, ?, ?, ?, ?, ?, ?, 'off')""",
            (entry["name"], entry.get("brand"), entry["kcal"], entry["protein"], entry["carbs"],
             entry["fat"], entry["fiber"], entry["sugar"], entry["sodium"]),
        )
        entry = {**entry, "id": int(cur.lastrowid)}
    except Exception:
        return None
    return entry


def _resolve_items(conn, uid: int, raw_items: list[dict[str, Any]],
                   off_fn: Callable[[str], Any] | None = None) -> list[dict[str, Any]]:
    out = []
    foods = [dict(r) for r in conn.execute(
        "SELECT * FROM foods WHERE (user_id IS NULL OR user_id = ? OR source = 'off')", (uid,)
    ).fetchall()]
    for it in raw_items[:20]:
        name = str(it.get("name") or "").strip()
        if not name:
            continue
        try:
            qty = float(it.get("quantity_g") or 0)
        except (TypeError, ValueError):
            qty = 0.0
        if qty <= 0:
            qty = 100.0
        qty = min(qty, 2000.0)
        matched = _match_food(conn, uid, name, foods)
        if matched:
            factor = qty / 100.0
            out.append({
                "name": name,
                "matched_name": matched["name"],
                "food_id": matched["id"],
                "quantity_g": round(qty, 1),
                "serving_label": matched["serving_name"] if abs(qty - float(matched["serving_g"] or 100)) < 0.5 else f"{qty:g} g",
                "kcal": round(float(matched["kcal"]) * factor, 1),
                "protein": round(float(matched["protein"]) * factor, 1),
                "carbs": round(float(matched["carbs"]) * factor, 1),
                "fat": round(float(matched["fat"]) * factor, 1),
                "fiber": round(float(matched["fiber"] or 0) * factor, 1),
                "confidence": it.get("confidence"),
                "source": "database",
            })
        elif (off := _try_off(conn, name, off_fn)) is not None:
            # Not in catalog: look it up on Open Food Facts, cache it, use real data.
            factor = qty / 100.0
            out.append({
                "name": name,
                "matched_name": off["name"],
                "food_id": off["id"],
                "quantity_g": round(qty, 1),
                "serving_label": f"{qty:g} g",
                "kcal": round(float(off["kcal"]) * factor, 1),
                "protein": round(float(off["protein"]) * factor, 1),
                "carbs": round(float(off["carbs"]) * factor, 1),
                "fat": round(float(off["fat"]) * factor, 1),
                "fiber": round(float(off["fiber"] or 0) * factor, 1),
                "confidence": it.get("confidence"),
                "source": "database",
            })
            foods.append(off)
        else:
            def num(k: str, cap: float = 100.0) -> float:
                try:
                    return min(cap, max(0.0, float(it.get(k) or 0)))
                except (TypeError, ValueError):
                    return 0.0
            factor = qty / 100.0
            kcal100 = num("kcal_100g", 1000.0) or num("kcal", 1000.0)
            out.append({
                "name": name,
                "matched_name": None,
                "food_id": None,
                "quantity_g": round(qty, 1),
                "serving_label": f"{qty:g} g (AI estimate)",
                "kcal": round(kcal100 * factor, 1),
                "protein": round(num("protein_100g") * factor, 1),
                "carbs": round(num("carbs_100g") * factor, 1),
                "fat": round(num("fat_100g") * factor, 1),
                "fiber": 0.0,
                "confidence": it.get("confidence"),
                "source": "ai_estimate",
            })
    # Merge duplicate lines for the same food (model may split portions).
    merged: list[dict] = []
    by_key: dict[str, dict] = {}
    for x in out:
        key = f"db:{x['food_id']}" if x.get("food_id") else f"name:{x['name'].lower()}"
        if key in by_key:
            m = by_key[key]
            for f in ("quantity_g", "kcal", "protein", "carbs", "fat", "fiber"):
                m[f] = round(float(m.get(f) or 0) + float(x.get(f) or 0), 1)
        else:
            by_key[key] = x
            merged.append(x)
    return merged


class TextMealPayload(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    date: str | None = None
    meal: str = "lunch"


@router.post("/parse-text")
async def parse_text(payload: TextMealPayload, user: dict = Depends(current_user)) -> dict:
    try:
        raw = await llm.parse_meal_text(payload.text)
    except llm.LLMUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except (ValueError, json.JSONDecodeError):
        raise HTTPException(status_code=502, detail="Local model returned an unreadable response. Try rephrasing.")
    with get_db() as conn:
        items = _resolve_items(conn, user["id"], raw)
    totals = {k: round(sum(float(i[k]) for i in items), 1) for k in ("kcal", "protein", "carbs", "fat", "fiber")}
    return {"date": parse_date(payload.date or today_iso()), "meal": payload.meal, "items": items, "totals": totals}


class PhotoMealPayload(BaseModel):
    image_base64: str = Field(min_length=50, max_length=12_000_000)
    hint: str = ""
    date: str | None = None
    meal: str = "lunch"


@router.post("/parse-photo")
async def parse_photo(payload: PhotoMealPayload, user: dict = Depends(current_user)) -> dict:
    if len(payload.image_base64) > 12_000_000:
        raise HTTPException(status_code=413, detail="Photo is too large (max ~8 MB).")
    _b64 = (payload.image_base64 or "").strip()
    if "," in _b64 and _b64.lower().startswith("data:"):
        _b64 = _b64.split(",", 1)[1].strip()
    if len(_b64) <= 100:
        raise HTTPException(status_code=422, detail="Photo data looks invalid.")
    try:
        _decoded = base64.b64decode(_b64, validate=True)
    except ValueError:  # binascii.Error is a ValueError subclass
        raise HTTPException(status_code=422, detail="Photo data is not valid base64.")
    _is_img = (
        _decoded[:3] == b"\xff\xd8\xff" or _decoded[:8] == b"\x89PNG\r\n\x1a\n"
        or (_decoded[:4] == b"RIFF" and _decoded[8:12] == b"WEBP")
        or _b64.startswith("/9j/") or _b64.startswith("iVBOR")
    )
    if not _is_img:
        raise HTTPException(status_code=422, detail="Photo data is not a JPEG/PNG/WebP image.")
    try:
        data = await llm.parse_meal_photo(payload.image_base64, payload.hint)
    except llm.LLMUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except (ValueError, json.JSONDecodeError):
        raise HTTPException(status_code=502, detail="Local vision model returned an unreadable response. Try another photo.")
    raw = data.get("items") if isinstance(data, dict) else []
    with get_db() as conn:
        items = _resolve_items(conn, user["id"], raw or [])
    totals = {k: round(sum(float(i[k]) for i in items), 1) for k in ("kcal", "protein", "carbs", "fat", "fiber")}
    return {
        "date": parse_date(payload.date or today_iso()), "meal": payload.meal, "items": items, "totals": totals,
        "notes": str(data.get("notes", ""))[:240] if isinstance(data, dict) else "",
    }


class CoachPayload(BaseModel):
    force: bool = False
    date: str | None = None


@router.post("/coach")
async def ai_coach(payload: CoachPayload, user: dict = Depends(current_user)) -> dict:
    day = parse_date(payload.date or today_iso())
    with get_db() as conn:
        material = coach_material(conn, user["id"], day)
    ctx = material["ctx"]
    est = ctx["estimate"]
    # Cache is content-addressed so it invalidates automatically when the user logs new data
    digest = {
        "date": day,
        "profile": {
            "height_cm": ctx["profile"]["height_cm"], "goal_weight_kg": ctx["goal_weight_kg"],
            "target_calories": ctx["profile"]["target_calories"], "protein_target_g": ctx["profile"]["protein_target_g"],
        },
        "trend_weight_kg": est["trend_weight_kg"],
        "adaptive_tdee": est["adaptive_tdee"],
        "tdee_confidence": est["confidence"],
        "rate_kg_wk": est["rate_kg_wk"],
        "recommended_calories": ctx["recommendation"]["calories"],
        "nutrition_7d": ctx["nutrition"]["averages"], "days_logged_7d": ctx["nutrition"]["days_logged"],
        "sessions_last_7d": ctx["sessions_last_7d"], "target_sessions": ctx["target_sessions"],
        "plateaus": [{"name": p["name"], "slope_kg_wk": p["slope_kg_wk"], "sessions": p["sessions"]} for p in ctx["plateau_exercises"][:4]],
        "sleep_avg_7d": ctx["sleep_avg"], "steps_avg_7d": ctx["steps_avg"],
        "readiness": ctx["readiness"]["readiness"], "body": ctx["body"],
        "rule_insights": [{"tone": i["tone"], "title": i["title"]} for i in material["insights"][:5]],
    }
    fingerprint = hashlib.sha1(json.dumps(digest, sort_keys=True, default=str).encode()).hexdigest()[:12]
    cache_key = f"coach:{user['id']}:{day}:{fingerprint}"
    if not payload.force:
        with get_db() as conn:
            row = conn.execute("SELECT payload FROM ai_cache WHERE cache_key = ?", (cache_key,)).fetchone()
            if row:
                try:
                    return {**json.loads(row["payload"]), "cached": True}
                except ValueError:
                    pass
    source = "llm"
    model_used = await llm.resolve_text_model()
    try:
        result = await llm.coach_summary(digest)
        model = model_used
    except (llm.LLMUnavailable, ValueError, json.JSONDecodeError):
        # Deterministic fallback when local model is offline or malformed
        top = material["insights"][:3]
        result = {
            "headline": top[0]["title"] if top else "Daily check-in",
            "summary": " ".join(i["body"] for i in top[:2]) or "Log your weight, food and training to unlock coach analysis.",
            "actions": [i["body"] for i in top[:3]],
        }
        source = "rules"
        model = "rules-engine"
    payload_out = {
        **result, "source": source, "model": model,
        "generated_at": datetime.now(timezone.utc).isoformat(), "date": day,
    }
    if source == "llm":
        with get_db() as conn:
            conn.execute(
                """INSERT INTO ai_cache(cache_key, payload, created_at) VALUES (?, ?, datetime('now'))
                   ON CONFLICT(cache_key) DO UPDATE SET payload=excluded.payload, created_at=datetime('now')""",
                (cache_key, json.dumps(payload_out)),
            )
    return {**payload_out, "cached": False}
