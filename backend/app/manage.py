"""Local account + profile setup helper.

Run inside the app container:
    python -m app.manage show
    python -m app.manage setup

`setup` creates the single account when none exists, or updates the existing
account's email, password and profile/targets. It is interactive so passwords
are never passed on the command line.
"""
from __future__ import annotations

import argparse
import getpass
import re
import sys
from typing import Any

from .db import get_db, init_db
from .ml.tdee import formula_tdee, recommended_intake
from .routers.helpers import today_iso
from .security import hash_password
from .services.seed import ensure_catalog, seed_user

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ACTIVITY = {"1": "sedentary", "2": "light", "3": "moderate", "4": "very", "5": "athlete"}


def _ask(label: str, default: Any = "") -> str:
    d = "" if default is None else str(default)
    suffix = f" [{d}]" if d != "" else ""
    value = input(f"{label}{suffix}: ").strip()
    return value if value != "" else d


def _ask_float(label: str, default: float | None, lo: float, hi: float, required: bool = False) -> float | None:
    while True:
        raw = _ask(label, "" if default is None else f"{default:g}")
        if raw == "":
            if required:
                print("  This value is required.")
                continue
            return None
        try:
            v = float(raw)
        except ValueError:
            print("  Enter a number.")
            continue
        if v < lo or v > hi:
            print(f"  Enter a value between {lo:g} and {hi:g}.")
            continue
        return v


def _ask_choice(label: str, options: dict[str, str], default: str) -> str:
    print(label)
    for k, v in options.items():
        print(f"  {k}) {v}")
    while True:
        raw = _ask("Choose", default).lower()
        if raw in options:
            return options[raw]
        if raw in options.values():
            return raw
        print("  Choose one of the listed options.")


def show() -> int:
    init_db()
    with get_db() as conn:
        u = conn.execute("SELECT id, email, created_at FROM users ORDER BY id LIMIT 1").fetchone()
        if not u:
            print("No Soma account exists yet. Run: ./scripts/soma-setup.sh")
            return 0
        p = conn.execute("SELECT * FROM profiles WHERE user_id = ?", (u["id"],)).fetchone()
        print(f"Account: {u['email']}  (id {u['id']}, created {u['created_at']})")
        if p:
            print(f"Profile: {p['name'] or '—'} · {p['sex']} · age {p['age']} · {p['height_cm']} cm · onboarding={'done' if p['onboarding_done'] else 'not done'}")
            print(f"Targets: {p['target_calories']} kcal · protein {p['protein_target_g']} g · goal {p['goal_weight_kg']} kg @ {p['goal_rate_kg_wk']} kg/wk")
    return 0


def setup() -> int:
    init_db()
    with get_db() as conn:
        ensure_catalog(conn)
        u = conn.execute("SELECT id, email FROM users ORDER BY id LIMIT 1").fetchone()
        if u:
            p = conn.execute("SELECT * FROM profiles WHERE user_id = ?", (u["id"],)).fetchone()
            uid = int(u["id"])
            print("Existing Soma account found. Press Enter to keep any current value.")
        else:
            p = None
            uid = None
            print("No account yet — creating the single local Soma account.")
            print("Press Enter to accept defaults.")

        old_email = u["email"] if u else ""
        while True:
            email = _ask("Login email", old_email or "you@example.com").strip().lower()
            if not EMAIL_RE.match(email) or len(email) > 254:
                print("  Enter a valid email address.")
                continue
            if u and conn.execute("SELECT 1 FROM users WHERE email = ? AND id != ?", (email, uid)).fetchone():
                print("  That email is already in use.")
                continue
            break

        new_password = getpass.getpass("New password (min 8 chars, leave blank to keep current): " if u else "Password (min 8 chars): ")
        if new_password:
            if len(new_password) < 8:
                print("Password must be at least 8 characters. Nothing changed.", file=sys.stderr)
                return 1
            confirm = getpass.getpass("Confirm password: ")
            if confirm != new_password:
                print("Passwords did not match. Nothing changed.", file=sys.stderr)
                return 1
        elif not u:
            print("A password is required for a new account.", file=sys.stderr)
            return 1

        # Profile defaults
        latest = conn.execute(
            "SELECT weight_kg, waist_cm, neck_cm, hip_cm FROM body_logs WHERE user_id = ? ORDER BY date DESC LIMIT 1",
            (uid,),
        ).fetchone() if u else None
        cur_name = p["name"] if p else ""
        cur_sex = p["sex"] if p else "male"
        cur_age = p["age"] if p else 25
        cur_height = p["height_cm"] if p else 175.0
        cur_weight = (latest["weight_kg"] if latest and latest["weight_kg"] else None) or (p["start_weight_kg"] if p else None)
        cur_waist = (latest["waist_cm"] if latest else None) or (p["waist_cm"] if p and "waist_cm" in p.keys() else None)
        cur_neck = latest["neck_cm"] if latest else None
        cur_hip = latest["hip_cm"] if latest else None
        cur_goal = p["goal_weight_kg"] if p and p["goal_weight_kg"] else 75.0
        cur_rate = p["goal_rate_kg_wk"] if p and p["goal_rate_kg_wk"] is not None else 0.5
        cur_activity = p["activity_level"] if p else "moderate"
        cur_steps = p["steps_target"] if p and p["steps_target"] else 9000

        print("\nProfile")
        name = _ask("Name", cur_name)
        sex = _ask_choice("Sex", {"1": "male", "2": "female"}, "1" if cur_sex == "male" else "2")
        age = int(_ask_float("Age", float(cur_age), 14, 100, required=True) or 25)
        height_cm = _ask_float("Height (cm)", float(cur_height), 120, 230, required=True) or 175.0
        weight_kg = _ask_float("Current weight (kg)", cur_weight, 35, 250, required=True) or 80.0
        waist_cm = _ask_float("Waist (cm, optional)", cur_waist, 40, 250)
        neck_cm = _ask_float("Neck (cm, optional)", cur_neck, 20, 80)
        hip_cm = _ask_float("Hip (cm, optional)", cur_hip, 50, 250)
        goal_weight = _ask_float("Goal weight (kg)", float(cur_goal), 35, 250, required=True) or weight_kg
        rate = _ask_float("Loss pace (kg/week, 0 = maintain, negative = gain)", float(cur_rate), -1.0, 1.0, required=True) or 0.0
        activity = _ask_choice(
            "Activity level",
            {"1": "sedentary", "2": "light", "3": "moderate", "4": "very active", "5": "athlete"},
            {"sedentary": "1", "light": "2", "moderate": "3", "very": "4", "athlete": "5"}.get(cur_activity, "3"),
        )
        steps = int(_ask_float("Daily steps target", float(cur_steps), 1000, 40000, required=True) or 9000)

        tdee = formula_tdee(weight_kg, height_cm, age, sex, activity)
        rec = recommended_intake(tdee, rate, tdee, "calibrating")
        cal = rec["calories"]
        protein = round(max(140.0, min(175.0, 1.8 * weight_kg)))
        fat = round(max(50.0, min(80.0, 0.75 * weight_kg)))
        carbs = round(max(120.0, (cal - protein * 4 - fat * 9) / 4.0))
        today = today_iso()

        if uid is None:
            cur = conn.execute("INSERT INTO users(email, password_hash) VALUES (?, ?)", (email, hash_password(new_password)))
            uid = int(cur.lastrowid)
            seed_user(conn, uid)
        else:
            cols = ["email = ?"]
            vals: list[Any] = [email]
            if new_password:
                cols.append("password_hash = ?")
                vals.append(hash_password(new_password))
            vals.append(uid)
            conn.execute(f"UPDATE users SET {', '.join(cols)} WHERE id = ?", vals)
            if new_password:
                conn.execute("DELETE FROM sessions WHERE user_id = ?", (uid,))

        conn.execute(
            """UPDATE profiles SET name=?, sex=?, age=?, height_cm=?,
                 start_weight_kg=COALESCE(start_weight_kg, ?), goal_weight_kg=?, goal_rate_kg_wk=?,
                 activity_level=?, target_calories=?, protein_target_g=?, fat_target_g=?, carb_target_g=?,
                 steps_target=?, onboarding_done=1 WHERE user_id=?""",
            (name, sex, age, height_cm, weight_kg, goal_weight, rate, activity, cal, protein, fat, carbs, steps, uid),
        )
        conn.execute(
            """INSERT INTO body_logs(user_id, date, weight_kg, waist_cm, neck_cm, hip_cm) VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(user_id, date) DO UPDATE SET
                 weight_kg=excluded.weight_kg,
                 waist_cm=COALESCE(excluded.waist_cm, body_logs.waist_cm),
                 neck_cm=COALESCE(excluded.neck_cm, body_logs.neck_cm),
                 hip_cm=COALESCE(excluded.hip_cm, body_logs.hip_cm)""",
            (uid, today, weight_kg, waist_cm, neck_cm, hip_cm),
        )
        conn.execute("INSERT OR IGNORE INTO daily_logs(user_id, date) VALUES (?, ?)", (uid, today))

    print("\nSaved.")
    print(f"  Login:    {email}")
    print(f"  Password: {'updated' if new_password else 'unchanged'}")
    print(f"  Profile:  {name or '—'} · {sex} · {age} · {height_cm:g} cm · {weight_kg:g} kg")
    print(f"  Targets:  {cal} kcal · protein {protein} g · fat {fat} g · carbs {carbs} g")
    print(f"  Goal:     {goal_weight:g} kg at {rate:g} kg/week")
    if new_password and u:
        print("  All existing sessions were signed out.")
    print(f"\nOpen http://localhost:8642/login and sign in with {email}.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m app.manage", description="Soma local account/profile helper")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("show", help="show the current account and profile (no secrets)")
    sub.add_parser("setup", help="interactively create/update login email, password and profile")
    args = parser.parse_args()
    if args.cmd == "show":
        return show()
    if args.cmd == "setup":
        try:
            return setup()
        except (KeyboardInterrupt, EOFError):
            print("\nCancelled — nothing changed.", file=sys.stderr)
            return 130
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
