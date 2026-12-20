"""Local account and baseline setup helpers.

Run inside the app container:
    python -m app.manage show       # current login email + onboarding status (no secrets)
    python -m app.manage account    # create/update login email + password ONLY
    python -m app.manage baseline   # optional CLI baseline/profile setup (same data as onboarding)

Day-to-day baseline editing lives in the app: onboarding wizard on first sign-in,
then Settings → Profile & goal / Daily targets.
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


def _valid_email() -> str:
    while True:
        email = _ask("Login email", "you@example.com").strip().lower()
        if EMAIL_RE.match(email) and len(email) <= 254:
            return email
        print("  Enter a valid email address.")


def show() -> int:
    init_db()
    with get_db() as conn:
        u = conn.execute("SELECT id, email, created_at FROM users ORDER BY id LIMIT 1").fetchone()
        if not u:
            print("No Soma account exists yet. Run: ./scripts/soma-setup.sh")
            return 0
        p = conn.execute("SELECT onboarding_done FROM profiles WHERE user_id = ?", (u["id"],)).fetchone()
        print(f"Account: {u['email']}  (id {u['id']}, created {u['created_at']})")
        if p and p["onboarding_done"]:
            print("Baseline: set")
        else:
            print("Baseline: not set yet — sign in and complete the onboarding wizard (or run ./scripts/soma-baseline.sh).")
    return 0


def account() -> int:
    """Create/update login email + password only. Never touches profile, targets or logs."""
    init_db()
    with get_db() as conn:
        ensure_catalog(conn)
        u = conn.execute("SELECT id, email FROM users ORDER BY id LIMIT 1").fetchone()
        if u:
            old_email, uid = u["email"], int(u["id"])
            print("Existing Soma account. Press Enter to keep the current email or password.")
        else:
            old_email, uid = "", None
            print("No account yet — creating the single local login.")
            print("Profile and baseline setup happen after you sign in (or via ./scripts/soma-baseline.sh).")

        while True:
            email = _ask("Login email", old_email or "you@example.com").strip().lower()
            if not EMAIL_RE.match(email) or len(email) > 254:
                print("  Enter a valid email address.")
                continue
            if uid and conn.execute("SELECT 1 FROM users WHERE email = ? AND id != ?", (email, uid)).fetchone():
                print("  That email is already in use.")
                continue
            break

        new_password = getpass.getpass(
            "New password (min 8 chars, leave blank to keep current): " if uid else "Password (min 8 chars): "
        )
        if new_password:
            if len(new_password) < 8:
                print("Password must be at least 8 characters. Nothing changed.", file=sys.stderr)
                return 1
            confirm = getpass.getpass("Confirm password: ")
            if confirm != new_password:
                print("Passwords did not match. Nothing changed.", file=sys.stderr)
                return 1
        elif not uid:
            print("A password is required for a new account.", file=sys.stderr)
            return 1

        if uid is None:
            cur = conn.execute("INSERT INTO users(email, password_hash) VALUES (?, ?)", (email, hash_password(new_password)))
            uid = int(cur.lastrowid)
            seed_user(conn, uid)  # creates default profile (onboarding_done=0), plan, programme, reminders
            onboarding_done = False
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
            row = conn.execute("SELECT onboarding_done FROM profiles WHERE user_id = ?", (uid,)).fetchone()
            onboarding_done = bool(row and row["onboarding_done"])

    print("\nAccount saved.")
    print(f"  Login:    {email}")
    print(f"  Password: {'updated' if new_password else 'unchanged'}")
    if new_password and u:
        print("  All existing sessions were signed out.")
    print(f"\nOpen http://localhost:8642/login and sign in with {email}.")
    if not onboarding_done:
        print("Next: the app will show the baseline setup wizard. You can also run ./scripts/soma-baseline.sh.")
    return 0


def baseline() -> int:
    """Optional CLI baseline setup. Mirrors the in-app onboarding wizard."""
    init_db()
    with get_db() as conn:
        ensure_catalog(conn)
        u = conn.execute("SELECT id, email FROM users ORDER BY id LIMIT 1").fetchone()
        if not u:
            print("No account yet. Create the login first: ./scripts/soma-setup.sh", file=sys.stderr)
            return 1
        uid = int(u["id"])
        p = conn.execute("SELECT * FROM profiles WHERE user_id = ?", (uid,)).fetchone()
        print(f"Baseline setup for {u['email']}. Press Enter to keep any current value.")

        latest = conn.execute(
            "SELECT weight_kg, waist_cm, neck_cm, hip_cm FROM body_logs WHERE user_id = ? ORDER BY date DESC LIMIT 1",
            (uid,),
        ).fetchone()
        cur_name = p["name"] if p else ""
        cur_sex = p["sex"] if p else "male"
        cur_age = p["age"] if p else 25
        cur_height = p["height_cm"] if p else 175.0
        cur_weight = (latest["weight_kg"] if latest and latest["weight_kg"] else None) or (p["start_weight_kg"] if p else None)
        cur_waist = latest["waist_cm"] if latest else None
        cur_neck = latest["neck_cm"] if latest else None
        cur_hip = latest["hip_cm"] if latest else None
        cur_goal = p["goal_weight_kg"] if p and p["goal_weight_kg"] else 75.0
        cur_rate = p["goal_rate_kg_wk"] if p and p["goal_rate_kg_wk"] is not None else 0.5
        cur_activity = p["activity_level"] if p else "moderate"
        cur_steps = p["steps_target"] if p and p["steps_target"] else 9000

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

    print("\nBaseline saved.")
    print(f"  Profile: {name or '—'} · {sex} · {age} · {height_cm:g} cm · {weight_kg:g} kg")
    print(f"  Targets: {cal} kcal · protein {protein} g · fat {fat} g · carbs {carbs} g")
    print(f"  Goal:    {goal_weight:g} kg at {rate:g} kg/week")
    print("\nOpen the app and continue from Today. Edit later in Settings.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m app.manage", description="Soma local account/baseline helper")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("show", help="show current account email and baseline status (no secrets)")
    sub.add_parser("account", help="create/update login email + password only")
    sub.add_parser("baseline", help="optional CLI profile/baseline setup")
    args = parser.parse_args()
    try:
        if args.cmd == "show":
            return show()
        if args.cmd in ("account", "setup"):
            return account()
        if args.cmd == "baseline":
            return baseline()
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled — nothing changed.", file=sys.stderr)
        return 130
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
