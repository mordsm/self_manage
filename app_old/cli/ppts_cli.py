import json

from pathlib import Path
import random
from datetime import datetime, timedelta , date
from self_manage.app_old.services.plan_generator import create_or_get_today_plan_db
from db_log import log_today_db

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
EVENTS_FILE = SCRIPT_DIR / "events.jsonl"

CONFIG_FILES = {
    "planner_profiles": PROJECT_ROOT / "planner_profiles.json",
    "context_rules": PROJECT_ROOT / "context_rules.json",
    "brain_domains": PROJECT_ROOT / "brain_domains.json",
    "cognitive_exercises": PROJECT_ROOT / "cognitive_exercises.json",
    "mental_exercises": PROJECT_ROOT / "mental_exercises.json",
    "physical_exercises": PROJECT_ROOT / "physical_exercises.json",

}



def _load_json(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Missing config file: {path}")
    return json.loads(path.read_text(encoding="utf-8"))

def ask_yes_no_default_no(prompt: str) -> bool:
    s = input(f"{prompt} [default: NO] (y/yes to confirm): ").strip().lower()
    return s in ("y", "yes", "1", "true")

def choose_from_list(title: str, options: list[str]) -> int:
    print(title)
    for i, opt in enumerate(options, start=1):
        print(f"{i}. {opt}")
    print("0. none / cancel")
    try:
        return int(input("Choose number: ").strip())
    except ValueError:
        return -1

def _append_event(event: dict) -> None:
    with EVENTS_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")

def _iter_events():
    if not EVENTS_FILE.exists():
        return
    with EVENTS_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)

def _today_str() -> str:
    return datetime.now().date().isoformat()

def _event_date_str(ev: dict) -> str | None:
    ts = ev.get("ts")
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts).date().isoformat()
    except Exception:
        # אם שמרת ts בפורמט אחר — ניפול ל־None
        return None


def _read_last_event(event_type: str) -> dict | None:
    if not EVENTS_FILE.exists():
        return None
    last = None
    with EVENTS_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            ev = json.loads(line)
            if ev.get("event_type") == event_type:
                last = ev
    return last

def _load_catalog_for(load_domain: str) -> dict:
    if load_domain == "cognitive":
        domains_cfg = _load_json(CONFIG_FILES["brain_domains"])
        ex_cfg = _load_json(CONFIG_FILES["cognitive_exercises"])
        # cognitive: domains list in brain_domains, exercises map in cognitive_exercises["domains"]
        domains = domains_cfg["domains"]
        exercises_map = ex_cfg["domains"]
        return {"domains": domains, "exercises": exercises_map, "domain_key": "brain_domain"}
    elif load_domain == "mental":
        cfg = _load_json(CONFIG_FILES["mental_exercises"])
        return {"domains": cfg["domains"], "exercises": cfg["exercises"], "domain_key": "mental_domain"}
    elif load_domain == "physical":
        cfg = _load_json(CONFIG_FILES["physical_exercises"])
        return {"domains": cfg["domains"], "exercises": cfg["exercises"], "domain_key": "physical_domain"}
    else:
        raise ValueError("Unknown load_domain")
def _domain_counts_last_days(load_domain: str, domain_key: str, days: int = 7) -> dict[str, int]:
    cutoff = datetime.now() - timedelta(days=days)
    counts: dict[str, int] = {}
    for ev in _iter_events():
        if ev.get("event_type") != "action_log":
            continue
        p = ev.get("payload", {})
        if p.get("load_domain") != load_domain:
            continue
        try:
            ts = datetime.fromisoformat(ev.get("ts", ""))
        except Exception:
            continue
        if ts < cutoff:
            continue
        d = p.get(domain_key)
        if not d:
            continue
        counts[d] = counts.get(d, 0) + 1
    return counts

def _weighted_choice(options: list[str], weights: list[float]) -> str:
    total = sum(weights)
    r = random.random() * total
    upto = 0.0
    for opt, w in zip(options, weights):
        upto += w
        if upto >= r:
            return opt
    return options[-1]

def _pick_domain_weighted(domain_ids: list[str], counts: dict[str, int]) -> str:
    weights = [1.0 / (1.0 + counts.get(d, 0)) for d in domain_ids]
    return _weighted_choice(domain_ids, weights)

def _pick_n_distinct_domains(domain_ids: list[str], counts: dict[str, int], n: int) -> list[str]:
    ids = domain_ids[:]
    picked: list[str] = []
    for _ in range(min(n, len(ids))):
        d = _pick_domain_weighted(ids, counts)
        picked.append(d)
        ids = [x for x in ids if x != d]
    return picked

def _pick_exercise_for(domain_id: str, exercises_map: dict) -> dict:
    ex_list = exercises_map.get(domain_id, [])
    if not ex_list:
        raise ValueError(f"No exercises for domain: {domain_id}")
    return random.choice(ex_list)

def _enrich_item(load_domain: str, domain_key: str, domain_id: str, ex: dict) -> dict:
    # ex is the exercise dict from JSON (already contains notes/how_to/measurement/..)
    item = {
        "load_domain": load_domain,
        domain_key: domain_id,

        "exercise_id": ex.get("id"),
        "label": ex.get("label"),
        "minutes": int(ex.get("minutes_default", 8)),

        # explanation payload
        "notes": ex.get("notes"),
        "how_to": ex.get("how_to"),
        "measurement": ex.get("measurement"),
        "common_mistakes": ex.get("common_mistakes"),

        # scoring schema
        "score_schema": ex.get("score", {"type": "none", "prompt": "score"})
    }
    return item


def generate_daily_auto_plan():
    # --- load catalogs ---
    brain_domains_cfg = _load_json(CONFIG_FILES["brain_domains"])
    cognitive_ex_cfg = _load_json(CONFIG_FILES["cognitive_exercises"])["domains"]

    mental_cfg = _load_json(CONFIG_FILES["mental_exercises"])
    mental_domains = mental_cfg["domains"]
    mental_ex = mental_cfg["exercises"]

    physical_cfg = _load_json(CONFIG_FILES["physical_exercises"])
    physical_domains = physical_cfg["domains"]
    physical_ex = physical_cfg["exercises"]

    # --- domain ids ---
    cog_domain_ids = [d["id"] for d in brain_domains_cfg["domains"]]
    mental_domain_ids = [d["id"] for d in mental_domains]
    phys_domain_ids = [d["id"] for d in physical_domains]

    # --- coverage counts (7 days) ---
    cog_counts = _domain_counts_last_days("cognitive", "brain_domain", days=7)
    mental_counts = _domain_counts_last_days("mental", "mental_domain", days=7)
    phys_counts = _domain_counts_last_days("physical", "physical_domain", days=7)

    # --- choose domains ---
    cog_two = _pick_n_distinct_domains(cog_domain_ids, cog_counts, n=2)     # 2 brain
    phys_three = _pick_n_distinct_domains(phys_domain_ids, phys_counts, n=3)  # 3 physical
    mental_one = _pick_domain_weighted(mental_domain_ids, mental_counts)   # 1 mental

    items = []

    # --- cognitive items ---
    for dom in cog_two:
        ex = _pick_exercise_for(dom, cognitive_ex_cfg)
        items.append(_enrich_item("cognitive", "brain_domain", dom, ex))

    # --- physical items ---
    for dom in phys_three:
        ex = _pick_exercise_for(dom, physical_ex)
        items.append(_enrich_item("physical", "physical_domain", dom, ex))

    # --- mental item ---
    ex = _pick_exercise_for(mental_one, mental_ex)
    items.append(_enrich_item("mental", "mental_domain", mental_one, ex))

    plan = {
        "ts": datetime.now().isoformat(),
        "date": datetime.now().date().isoformat(),
        "items": items
    }
    return plan


def check_in():
    print("PPTS Check-in (1–5)")
    energy = int(input("Energy: "))
    stress = int(input("Stress: "))
    mental_fatigue = int(input("Mental fatigue: "))
    motivation = int(input("Motivation: "))
    focus = int(input("Focus expectation: "))

    data = {
        "ts": datetime.now().isoformat(),
        "event_type": "state_interview",
        "payload": {
            "energy": energy,
            "stress": stress,
            "mental_fatigue": mental_fatigue,
            "motivation": motivation,
            "focus_expectation": focus,
            "confidence": 0.7
        }
    }

    with open("events.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(data) + "\n")

    print("✔ Check-in saved")
def print_plan(plan):
    for i, it in enumerate(sorted(plan.items, key=lambda x: x.order_index), start=1):
        ex = it.exercise
        dom = it.domain
        print(f"{i}. {it.kind} | {dom.slug} | {ex.slug} | {it.minutes_planned} min")
        if ex.notes: print(f"   notes: {ex.notes}")
        if isinstance(ex.how_to, list):
            print("   how_to:")
            for j, step in enumerate(ex.how_to, start=1):
                print(f"     {j}. {step}")
        if ex.measurement: print(f"   measurement: {ex.measurement}")
        print("")

def today():
    # 1) Load configs from project root (folder above)
    planner_profiles = _load_json(CONFIG_FILES["planner_profiles"])
    profiles_by_id = {p["id"]: p for p in planner_profiles["profiles"]}

    # 2) Read last check-in
    last = _read_last_event("state_interview")
    if not last:
        print("No check-in found yet.")
        print("Run: python .\\ppts.py check-in")
        return

    s = last["payload"]
    energy = int(s.get("energy", 3))
    stress = int(s.get("stress", 3))
    mental_fatigue = int(s.get("mental_fatigue", 3))
    motivation = int(s.get("motivation", 3))
    focus = int(s.get("focus_expectation", 3))
    confidence = float(s.get("confidence", 0.7))

    # 3) Simple context rules (v0, no baseline)
    if energy <= 2 and stress >= 4:
        context = "LOW_ENERGY_HIGH_STRESS"
        profile_id = "low_load"
        why = ["energy נמוך", "stress גבוה"]
    elif mental_fatigue >= 4:
        context = "MENTAL_FATIGUE"
        profile_id = "light_cognitive"
        why = ["עייפות מנטלית גבוהה"]
    elif motivation <= 2 and energy >= 3 and stress <= 3:
        context = "LOW_MOTIVATION_GOOD_CAPACITY"
        profile_id = "activation_microsteps"
        why = ["מוטיבציה נמוכה", "אנרגיה סבירה"]
    elif energy >= 4 and stress <= 2 and focus >= 4 and confidence >= 0.7:
        # optional: allow a strong day to pick structured/deep
        context = "READY_FOR_DEEP_WORK"
        profile_id = "deep_work"
        why = ["אנרגיה גבוהה", "סטרס נמוך", "פוקוס גבוה"]
    elif energy >= 3 and stress <= 3 and focus >= 3:
        context = "GOOD_CAPACITY_MODERATE_FOCUS"
        profile_id = "focused_execution"
        why = ["יכולת טובה", "פוקוס סביר"]
    else:
        context = "BASELINE_MAINTENANCE"
        profile_id = "baseline"
        why = ["אין טריגר חזק למצב אחר"]

    prof = profiles_by_id.get(profile_id)
    if not prof:
        print(f"Profile '{profile_id}' not found in planner_profiles.json")
        return

    primary = prof["templates"]["primary"][0]
    fallback = prof["templates"]["fallback"][0]
    secondary = prof["templates"].get("secondary", [])
    print("")
    print("AUTO DAILY (DB):")

    
    # build context_snapshot (store check-in + derived state in DB plan)
    context_snapshot = {
    "context": context,
    "profile_id": profile_id,
    "why": why,
    "check_in": {
        "energy": energy,
        "stress": stress,
        "mental_fatigue": mental_fatigue,
        "motivation": motivation,
        "focus_expectation": focus,
        "confidence": confidence,
    },
    }

    
    plan = create_or_get_today_plan_db(
        plan_date=date.today(),
        overwrite=True,                 # set False if you want to keep existing plan for today
        context_snapshot=context_snapshot,
    )
    from datetime import timezone
# Optional: also write to events.jsonl for backward-compatibility
    _append_event({
    "ts": datetime.now(timezone.utc).isoformat(),
    "event_type": "plan_generated_db",
    "payload": {
        "plan_date": str(plan.plan_date),
        "algorithm_version": plan.algorithm_version,
        "context_snapshot": context_snapshot,
        "items": [
            {
                "kind": it.kind,
                "domain": it.domain.slug,
                "exercise": it.exercise.slug,
                "label": it.exercise.label,
                "minutes": it.minutes_planned,
            }
            for it in sorted(plan.items, key=lambda x: x.order_index)
        ]
    }
})

    for i, it in enumerate(sorted(plan.items, key=lambda x: x.order_index), start=1):
        ex = it.exercise
        dom = it.domain
        mins = it.minutes_planned

        print(f"{i}. {it.kind} | {dom.slug} | {ex.label} ({ex.slug}) | {mins} min")

        if ex.notes:
            print(f"   notes: {ex.notes}")

        if isinstance(ex.how_to, list) and ex.how_to:
            print("   how_to:")
            for j, step in enumerate(ex.how_to, start=1):
                print(f"     {j}. {step}")

        if ex.measurement:
            print(f"   measurement: {ex.measurement}")

        if isinstance(ex.common_mistakes, list) and ex.common_mistakes:
            print("   common_mistakes:")
            for m in ex.common_mistakes:
                print(f"     - {m}")

        # score prompt
        if getattr(ex, "score_type", None) and ex.score_type != "none":
            prompt = ex.score_prompt or "score"
            print(f"   score: [{ex.score_type}] {prompt}")

        print("")

   

def _get_last_plan_for_today() -> dict | None:
    today = datetime.now().date().isoformat()
    last = None
    for ev in _iter_events():
        if ev.get("event_type") != "plan_generated":
            continue
        p = ev.get("payload", {})
        if p.get("date") == today:
            last = p
    return last

def log_action():
    plan = _get_last_plan_for_today()
    if not plan:
        print("No plan_generated found for today.")
        print("Run: python .\\ppts.py today")
        return

    items = plan["items"]

    while True:
        print("")
        print("Log from today's plan:")
        for i, it in enumerate(items, start=1):
            ld = it["load_domain"]
            ex = it["exercise_id"]
            mins = it["minutes"]
            if ld == "cognitive":
                dom = it["brain_domain"]
            elif ld == "physical":
                dom = it["physical_domain"]
            else:
                dom = it["mental_domain"]
            print(f"{i}. {ld} | {dom} | {ex} | {mins} min")
        print("0. cancel")

        try:
            choice = int(input("Choose item number: ").strip())
        except ValueError:
            print("Invalid.")
            continue

        if choice == 0:
            print("Done.")
            return

        if choice < 1 or choice > len(items):
            print("Invalid.")
            continue

        it = items[choice - 1]

    print("Log from today's plan:")
    for i, it in enumerate(items, start=1):
        ld = it["load_domain"]
        ex = it["exercise_id"]
        mins = it["minutes"]
        if ld == "cognitive":
            dom = it["brain_domain"]
        elif ld == "physical":
            dom = it["physical_domain"]
        else:
            dom = it["mental_domain"]
        print(f"{i}. {ld} | {dom} | {ex} | {mins} min")
    print("0. cancel")

    try:
        choice = int(input("Choose item number: ").strip())
    except ValueError:
        print("Invalid.")
        return
    if choice == 0:
        print("Cancelled.")
        return
    if choice < 1 or choice > len(items):
        print("Invalid.")
        return

    it = items[choice - 1]
    payload = {
        "load_domain": it["load_domain"],
        "exercise_id": it["exercise_id"],
        "minutes": it["minutes"]
    }
    # include the domain key
    if it["load_domain"] == "cognitive":
        payload["brain_domain"] = it["brain_domain"]
    elif it["load_domain"] == "physical":
        payload["physical_domain"] = it["physical_domain"]
    else:
        payload["mental_domain"] = it["mental_domain"]

    # score (optional)
    score_schema = it.get("score_schema", {"type": "none"})
    st = score_schema.get("type", "none")
    sp = score_schema.get("prompt", "score")
    if st != "none":
        raw = input(f"{sp} (or Enter to skip): ").strip()
        if raw != "":
            if st in ("scale_1_5", "scale_1_10"):
                payload["score"] = float(raw)
            elif st == "count":
                payload["score"] = int(raw)

    payload["completed"] = ask_yes_no_default_no("completed?")

    _append_event({
        "ts": datetime.now().isoformat(),
        "event_type": "action_log",
        "payload": payload
    })
    print("✔ action saved")

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python ppts.py [check-in|today]")
    elif sys.argv[1] == "check-in":
        check_in()
    elif sys.argv[1] == "today":
        today()
    elif sys.argv[1] in ("log"):
        log_today_db()

    elif sys.argv[1] in ("log", "action"):
      log_action()
