"""API integration flow test using a temporary data dir."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="soma-test-")
os.environ["SOMA_DATA_DIR"] = TMP
os.environ["SOMA_DISABLE_SCHEDULER"] = "1"
os.environ["SOMA_VAULT"] = TMP
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


DAY = "2026-12-20"  # fixed anchor date (a Sunday) — never relative to the run date
NEXT = "2026-12-21"  # Monday after DAY


def test_full_flow():
    with TestClient(app) as c:
        # first-run status
        assert c.get("/api/auth/status").json() == {"has_user": False, "authenticated": False, "user": None}
        # register
        r = c.post("/api/auth/register", json={"email": "me@example.com", "password": "supersecret123"})
        assert r.status_code == 200, r.text
        assert c.get("/api/auth/status").json()["authenticated"] is True
        # second register blocked
        assert c.post("/api/auth/register", json={"email": "x@y.com", "password": "supersecret123"}).status_code == 403
        # profile
        prof = c.get("/api/profile").json()["profile"]
        assert prof["onboarding_done"] == 0
        # foods search
        foods = c.get("/api/foods/search", params={"q": "soya"}).json()["foods"]
        assert foods and "soya" in foods[0]["name"].lower()
        soya = foods[0]
        # onboarding with baseline
        plan = c.get("/api/workouts/plan").json()
        assert len(plan["days"]) == 7
        exs = c.get("/api/workouts/exercises").json()["exercises"]
        assert len(exs) > 30
        bench = next(e for e in exs if e["name"] == "Flat Barbell Bench Press")
        r = c.post("/api/profile/onboarding", json={
            "name": "Demo Athlete", "weight_kg": 82, "height_cm": 175, "waist_cm": 88, "neck_cm": 38,
            "goal_weight_kg": 76, "goal_rate_kg_wk": 0.5,
            "baselines": [{"exercise_id": bench["id"], "weight_kg": 60, "reps": 8, "rir": 2}],
        })
        assert r.status_code == 200, r.text
        assert r.json()["targets"]["calories"] > 1500
        # body log + analysis
        r = c.post("/api/body/logs", json={"date": DAY, "weight_kg": 82.0, "waist_cm": 88.0})
        assert r.status_code == 200, r.text
        an = c.get("/api/body/analysis", params={"date": DAY}).json()
        assert an["latest"]["bodyfat_pct"] and an["forecast"]["end"]["weight"] < 85
        fc = c.get("/api/body/forecast", params={"weeks": 12, "calories": 2200, "date": DAY}).json()
        assert fc["forecast"]["weekly"][-1]["week"] == 12
        # log food
        r = c.post("/api/nutrition/log", json={"date": DAY, "food_id": soya["id"], "quantity_g": 75, "meal": "dinner"})
        assert r.status_code == 200, r.text
        assert r.json()["entry"]["protein"] > 30
        r = c.post("/api/nutrition/log", json={"date": DAY, "name": "Quick whey", "kcal": 120, "protein": 24, "carbs": 3, "fat": 1, "meal": "breakfast"})
        assert r.status_code == 200
        day = c.get("/api/nutrition/day", params={"date": DAY}).json()
        assert day["totals"]["protein"] > 50 and len(day["entries"]) == 2
        # recipe
        rice = next(f for f in c.get("/api/foods/search", params={"q": "white rice"}).json()["foods"])
        rec = c.post("/api/recipes", json={"name": "Soya rice bowl", "servings": 1, "items": [
            {"food_id": soya["id"], "quantity_g": 75}, {"food_id": rice["id"], "quantity_g": 200}]}).json()["recipe"]
        r = c.post("/api/nutrition/log", json={"date": DAY, "recipe_id": rec["id"], "servings": 1, "meal": "lunch"})
        assert r.status_code == 200, r.text
        # water + daily
        r = c.post("/api/daily/2026-12-20/water", json={"delta_ml": 500})
        assert r.json()["water_ml"] == 500
        r = c.put("/api/daily/2026-12-20", json={"sleep_hours": 7.2, "sleep_quality": 4, "soreness": 2, "energy": 4, "mood": 4, "steps": 9000, "creatine": 1})
        assert r.status_code == 200, r.text
        rd = c.get("/api/readiness", params={"date": DAY}).json()
        assert rd["readiness"]["score"] is not None
        # start workout on a Monday (2026-12-21 is Monday)
        plan = c.get("/api/workouts/plan", params={"date": NEXT}).json()
        monday = next(d for d in plan["days"] if d["weekday"] == 0)
        assert monday["exercises"][0]["recommendation"]["action"] in ("calibrate", "hold", "increase")
        st = c.post("/api/workouts/start", json={"plan_day_id": monday["id"], "date": NEXT}).json()
        sid = st["session"]["id"]
        detail = st["detail"]
        first_ex = detail["exercises"][0]
        r = c.post(f"/api/workouts/session/{sid}/sets", json={
            "exercise_id": first_ex["exercise_id"], "weight_kg": 20, "reps": 10, "rir": 2,
            "target_weight": first_ex["recommendation"]["suggested_weight_kg"], "target_reps": 10})
        assert r.status_code == 200, r.text
        set_id = r.json()["set"]["id"]
        r = c.put(f"/api/workouts/sets/{set_id}", json={"reps": 11, "rir": 1.5})
        assert r.json()["set"]["reps"] == 11
        fin = c.post(f"/api/workouts/session/{sid}/finish", json={"session_rpe": 8, "duration_min": 65}).json()
        assert fin["summary"]["working_sets"] == 1 and fin["summary"]["total_volume_kg"] == 440
        hist = c.get("/api/workouts/history").json()["sessions"]
        assert len(hist) == 1
        stats = c.get("/api/workouts/stats").json()
        assert stats["sessions_total"] == 1 and len(stats["exercises"]) == 1
        # start again same day -> new session; next recommendation should suggest +1 rep (20x12? last 11 at RIR 1.5 -> hold)
        st2 = c.post("/api/workouts/start", json={"plan_day_id": monday["id"], "date": "2026-12-22"}).json()
        assert st2["created"] is True
        rec_target = next(e for e in st2["detail"]["exercises"] if e["exercise_id"] == first_ex["exercise_id"])["recommendation"]
        assert rec_target["action"] in ("hold", "increase", "decrease")
        # cardio
        r = c.post("/api/cardio/logs", json={"date": DAY, "type": "run", "duration_min": 25, "distance_km": 5.0})
        assert r.status_code == 200, r.text
        cs = c.get("/api/cardio/stats", params={"end": DAY}).json()
        assert cs["best_run"] and cs["predictions"]["vdot"] > 20
        # insights
        ins = c.get("/api/insights/coach", params={"date": DAY}).json()
        assert len(ins["insights"]) >= 1 and "adaptive_tdee" in ins["metrics"]
        mod = c.get("/api/insights/model", params={"date": DAY}).json()
        assert len(mod["models"]) == 6
        # dashboard
        dash = c.get("/api/dashboard/today", params={"date": DAY}).json()
        assert dash["nutrition"]["totals"]["kcal"] > 0
        assert dash["targets"]["protein"] > 100
        assert dash["scorecard"]["max"] == 30 and "momentum" in dash
        wk = c.get("/api/insights/weekly", params={"date": DAY}).json()
        assert wk["max"] == 30 and len(wk["seven_metrics"]) == 7 and len(wk["breakdown"]) == 6
        prog = c.get("/api/program").json()  # default today: seeded start_date is the real today
        assert prog["week"] >= 1 and prog["phase"]["key"] and len(prog["phases"]) >= 10
        # private uploads endpoint exists and never exposes unknown files
        assert c.get("/uploads/whatever.jpg").status_code == 404
        # export
        exp = c.get("/api/profile/export").json()
        assert "food_logs" in exp and len(exp["food_logs"]) == 3
        # logout + login
        assert c.post("/api/auth/logout").json()["ok"]
        assert c.get("/api/profile").status_code == 401
        assert c.post("/api/auth/login", json={"email": "me@example.com", "password": "wrongpass"}).status_code == 401
        assert c.post("/api/auth/login", json={"email": "me@example.com", "password": "supersecret123"}).status_code == 200

        # ---------- v1.2 features ----------
        # Station card: increment/base + pain flag + swap
        r = c.put(f"/api/stations/{bench['id']}", json={
            "gym": "Home gym", "machine_series": "Test rack", "base_kg": 20, "increment_kg": 2.5,
            "seat_setting": "bench 2", "pain_flag": True, "pain_note": "shoulder", "swap_exercise_id": None,
        })
        assert r.status_code == 200, r.text
        assert r.json()["station"]["pain_flag"] is True
        st_list = c.get("/api/stations").json()["stations"]
        assert any(x["exercise_id"] == bench["id"] and x["seat_setting"] == "bench 2" for x in st_list)
        # life modes
        r = c.post("/api/life-modes", json={"mode": "exam", "start_date": DAY, "end_date": NEXT, "note": "end sems"})
        assert r.status_code == 200, r.text
        lm = c.get("/api/life-modes").json()
        assert lm["active"] and lm["active"]["mode"] == "exam"
        wk_grace = c.get("/api/insights/weekly", params={"date": DAY}).json()
        assert wk_grace["grace"] is True
        # recents + usual meals + copy
        rec = c.get("/api/nutrition/recents").json()
        assert rec["recents"] and rec["usuals"]
        r = c.post("/api/nutrition/copy", json={"from_date": DAY, "to_date": NEXT})
        assert r.status_code == 200 and r.json()["copied"] == 3, r.text
        copied_day = c.get("/api/nutrition/day", params={"date": NEXT}).json()
        assert len(copied_day["entries"]) == 3
        # weekly brief + saved review
        brief = c.get("/api/weekly-brief", params={"date": DAY}).json()["brief"]
        assert brief["week_start"] == "2026-12-14" and brief["wins"] and len(brief["priorities"]) >= 1
        r = c.post("/api/weekly-brief/review", json={
            "week_start": brief["week_start"], "wins": brief["wins"],
            "change_text": "Protein breakfast", "applied_action": brief["priorities"][0]["key"], "note": "test",
        })
        assert r.status_code == 200, r.text
        brief2 = c.get("/api/weekly-brief", params={"date": DAY}).json()["brief"]
        assert brief2["saved"] and brief2["saved"]["change_text"] == "Protein breakfast"
        # backup status endpoint
        bs = c.get("/api/backups/status").json()
        assert bs["accessible"] is False or "latest" in bs
        # ZIP export + import round trip
        zr = c.get("/api/profile/export", params={"format": "zip"})
        assert zr.status_code == 200 and zr.content[:2] == b"PK"
        import io
        r = c.post("/api/profile/import", files={"file": ("soma-export.zip", zr.content, "application/zip")})
        assert r.status_code == 200, r.text
        assert r.json()["imported"]["food_logs"] == 6

        # photo upload validation (valid PNG accepted, non-image rejected)
        import base64
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Y9ZKxkAAAAASUVORK5CYII=")
        r = c.post("/api/body/photos", files={"file": ("progress.png", png, "image/png")}, data={"date": DAY, "angle": "front"})
        assert r.status_code == 200, r.text
        photo_url = r.json()["photo"]["url"]
        assert c.get(photo_url).status_code == 200
        r = c.post("/api/body/photos", files={"file": ("note.txt", b"hello", "text/plain")}, data={"date": DAY})
        assert r.status_code == 400
        # account email change requires current password and updates login identity
        assert c.post("/api/auth/change-email", json={"current_password": "wrongpass", "new_email": "new@example.com"}).status_code == 401
        r = c.post("/api/auth/change-email", json={"current_password": "supersecret123", "new_email": "New@Example.com"})
        assert r.status_code == 200 and r.json()["email"] == "new@example.com", r.text
        assert c.get("/api/auth/status").json()["user"]["email"] == "new@example.com"
        assert c.post("/api/auth/logout").json()["ok"]
        assert c.post("/api/auth/login", json={"email": "new@example.com", "password": "supersecret123"}).status_code == 200
