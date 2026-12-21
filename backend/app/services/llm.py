"""Local Ollama integration: text meal parsing, vision meal parsing, coach summary."""
from __future__ import annotations

import json
import re
from typing import Any

import httpx

from .. import config


class LLMUnavailable(RuntimeError):
    pass


async def _model_names() -> list[str]:
    try:
        async with httpx.AsyncClient(timeout=3.5) as client:
            r = await client.get(f"{config.OLLAMA_URL}/api/tags")
            r.raise_for_status()
            return [m.get("name", "") for m in (r.json().get("models") or [])]
    except Exception:
        return []


def _has_model(names: list[str], wanted: str) -> bool:
    if not wanted:
        return False
    base = wanted.split(":")[0]
    return any(n == wanted or n.split(":")[0] == base for n in names)


async def resolve_text_model() -> str:
    names = await _model_names()
    for cand in [config.OLLAMA_TEXT_MODEL, "qwen3.5:4b", "qwen3.5:9b", "tev1:4b", "qwen3.5:2b"]:
        if _has_model(names, cand):
            return cand if any(n == cand for n in names) else next((n for n in names if n.split(":")[0] == cand.split(":")[0]), cand)
    for n in names:
        low = n.lower()
        if "embed" not in low and "bge" not in low and "vl" not in low:
            return n
    return config.OLLAMA_TEXT_MODEL


async def resolve_vision_model() -> str:
    names = await _model_names()
    for cand in [config.OLLAMA_VISION_MODEL, "qwen3-vl:8b-instruct", "qwen3-vl:8b", "qwen3-vl:4b-instruct", "gemma4:12b", "gemma3:12b"]:
        if _has_model(names, cand):
            return cand if any(n == cand for n in names) else next((n for n in names if n.split(":")[0] == cand.split(":")[0]), cand)
    return config.OLLAMA_VISION_MODEL


async def ollama_status() -> dict[str, Any]:
    names = await _model_names()
    text_model = await resolve_text_model()
    vision_model = await resolve_vision_model()
    return {
        "ollama_url": config.OLLAMA_URL,
        "online": bool(names),
        "models": names,
        "text_model": text_model,
        "vision_model": vision_model,
        "text_available": _has_model(names, text_model) and any(
            "embed" not in text_model.lower() and "bge" not in text_model.lower() for _ in [0]
        ),
        "vision_available": _has_model(names, vision_model) and "vl" in vision_model.lower() or _has_model(names, vision_model) and "gemma" in vision_model.lower(),
    }


async def ollama_chat(
    model: str,
    messages: list[dict[str, Any]],
    *,
    json_mode: bool = True,
    temperature: float = 0.1,
    num_predict: int = 900,
    timeout: float = 120.0,
) -> str:
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "stream": False,
        "think": False,  # structured JSON tasks don't need hidden chain-of-thought tokens
        "options": {"temperature": temperature, "num_predict": num_predict, "top_p": 0.9},
    }
    if json_mode:
        payload["format"] = "json"
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.post(f"{config.OLLAMA_URL}/api/chat", json=payload)
            if r.status_code >= 400:
                raise LLMUnavailable(f"Ollama returned {r.status_code}: {r.text[:200]}")
            data = r.json()
    except httpx.HTTPError as exc:
        raise LLMUnavailable(f"Ollama unreachable: {exc}") from exc
    content = ((data.get("message") or {}).get("content") or "").strip()
    if not content:
        raise LLMUnavailable("Local model returned an empty response")
    return content


def extract_json(text: str) -> Any:
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    t = t[t.find("{") : t.rfind("}") + 1] if "{" in t else t
    if not t:
        # try array
        if "[" in text and "]" in text:
            t = text[text.find("[") : text.rfind("]") + 1]
        else:
            raise ValueError("No JSON found")
    return json.loads(t)


TEXT_SYSTEM = """You extract food items from an Indian lacto-vegetarian athlete's meal description.
Return ONLY JSON in this exact shape:
{"items":[{"name":string,"quantity_g":number,"kcal_100g":number,"protein_100g":number,"carbs_100g":number,"fat_100g":number,"confidence":number}]}
Rules:
- Split compound meals into individual foods (e.g. "2 roti with paneer sabzi and dal" -> roti, paneer sabzi, dal).
- Split mixed bowls/cups into their component foods, estimating each component's grams separately (e.g. "oats with milk and banana" -> oats, milk, banana as 3 items; "milk coffee" stays ONE item because it is a single named drink, likewise named cooked dishes like bisibele bath, khichdi, pulao stay one item).
- Convert natural portions to grams: 1 roti/chapati=40g; 1 paratha=60g; 1 puri=15g; 1 idli=40g; 1 vada/medhu vada=60g; 1 dosa=90g; 1 katori dal/sabzi/sambar=150g; 1 bowl=200g; 1 cup cooked rice=180g; 1 full plate of cooked rice/dal dishes (bisibele bath, pulao, biryani, khichdi)=250g (so "2 full plates"=500g); 1 glass milk=250g; 1 cup milk coffee or milk tea=150g; 1 biscuit=12g; 1 cracker=12g; 1 egg=50g; 1 bread slice/toast=30g; 1 samosa=60g; 1 momos piece=20g; 1 scoop whey=30g; 1 banana=120g; 1 apple=180g; 1 handful nuts=20g; 1 tbsp oil/ghee=5g; 1 tsp sugar=5g; 100g paneer.
- Cooked bisibele bath is about 130 kcal/100g (not 250+). Sugarless means zero added sugar.
- Keep brand names in the item name (e.g. "Hide and Seek creme biscuit", not just "creme biscuit").
- Aggregate repeated portions of the same food into ONE item with summed grams ("2 plates of bisibele bath" -> one item, 500g).
- Per-100g values are for the food AS EATEN (cooked, including typical oil/ghee tempering) unless the user says dry/raw.
- If a portion is vague ("some rice", "a bowl of dal"), use the standard conversions above and set confidence lower (0.5-0.7) instead of omitting the item.
- If the quantity is given in grams, use it. If "2 roti" use 80g.
- Give realistic per-100g kcal/protein/carbs/fat for cooked Indian food. Do not omit any item.
- If there is no food in the text, return {"items":[]}."""

PHOTO_SYSTEM = """You are an expert nutritionist estimating an Indian home-cooked or restaurant meal from a photo.
Return ONLY JSON in this exact shape:
{"items":[{"name":string,"quantity_g":number,"kcal_100g":number,"protein_100g":number,"carbs_100g":number,"fat_100g":number,"confidence":number}],"notes":string}
Rules:
- Identify each distinct food on the plate/glass. Estimate the visible portion weight in grams realistically (use plate/cutlery scale).
- Give per-100g kcal, protein, carbs, fat for the cooked food as served (including typical oil). Be accurate, not optimistic.
- Roti/chapati ~40g each, paratha ~60g, idli ~40g, dosa ~90g, egg ~50g, bread slice ~30g, katori of dal/sabzi ~150g, bowl ~200g, full plate of cooked rice/dal dish ~250g, glass ~250ml, cup of milk coffee/tea ~150ml, 1 biscuit or cracker ~12g.
- Keep brand names in item names when visible. Aggregate repeated portions of the same food into one summed item.
- Confidence 0-1. Keep notes under 20 words."""

COACH_SYSTEM = """You are Soma, a concise evidence-based strength and nutrition coach for a 20-year-old lacto-vegetarian male cutting fat and keeping muscle.
You receive a JSON digest of his logged data. Return ONLY JSON:
{"headline": string (max 7 words), "summary": string (2-3 sentences, mention real numbers), "actions": [string, string, string]}
Rules:
- Be direct, calm and specific. No emojis, no hype, no medical claims.
- Prioritise: protein target, weekly rate of weight change, training consistency/plateaus, sleep, steps.
- If data is insufficient, say exactly what to log next.
- Never invent numbers that are not in the digest."""


async def parse_meal_text(text: str) -> list[dict[str, Any]]:
    model = await resolve_text_model()
    content = await ollama_chat(
        model,
        [{"role": "system", "content": TEXT_SYSTEM}, {"role": "user", "content": text[:2000]}],
        json_mode=True,
        timeout=75.0,
        num_predict=700,
    )
    data = extract_json(content)
    return data.get("items", []) if isinstance(data, dict) else []


async def parse_meal_photo(image_b64: str, hint: str = "") -> dict[str, Any]:
    if "," in image_b64[:80]:
        image_b64 = image_b64.split(",", 1)[1]
    user_text = "Analyse this meal photo." + (f" User note: {hint}" if hint else "")
    model = await resolve_vision_model()
    content = await ollama_chat(
        model,
        [
            {"role": "system", "content": PHOTO_SYSTEM},
            {"role": "user", "content": user_text, "images": [image_b64]},
        ],
        json_mode=True,
        timeout=240.0,
        num_predict=800,
    )
    data = extract_json(content)
    if isinstance(data, list):
        data = {"items": data, "notes": ""}
    return data


async def coach_summary(digest: dict[str, Any]) -> dict[str, Any]:
    model = await resolve_text_model()
    content = await ollama_chat(
        model,
        [
            {"role": "system", "content": COACH_SYSTEM},
            {"role": "user", "content": json.dumps(digest, ensure_ascii=False)[:6000]},
        ],
        json_mode=True,
        timeout=90.0,
        num_predict=450,
    )
    data = extract_json(content)
    if not isinstance(data, dict):
        raise ValueError("Coach response was not an object")
    return {
        "headline": str(data.get("headline", "Weekly check-in"))[:80],
        "summary": str(data.get("summary", ""))[:900],
        "actions": [str(a)[:240] for a in (data.get("actions") or [])][:4],
    }
