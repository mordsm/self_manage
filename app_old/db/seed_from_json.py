import sys
from pathlib import Path

APP_OLD_ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = APP_OLD_ROOT / "data"
sys.path.insert(0, str(APP_OLD_ROOT))

import json
from sqlalchemy import select
from db.engine import SessionLocal
from db.models import Domain, Exercise, ContentSource


FILES = {
    "brain_domains": DATA_ROOT / "brain_domains.json",
    "cognitive_ex": DATA_ROOT / "cognitive_exercises.json",
    "mental": DATA_ROOT / "mental_exercises.json",
    "physical": DATA_ROOT / "physical_exercises.json",
}

def load_json(p: Path):
    if not p.exists():
        raise FileNotFoundError(f"Missing file: {p}")
    return json.loads(p.read_text(encoding="utf-8"))

def upsert_domain(db, kind: str, slug: str, label: str, desc: str | None):
    d = db.scalar(select(Domain).where(Domain.kind == kind, Domain.slug == slug))
    if not d:
        d = Domain(kind=kind, slug=slug, label=label, desc=desc, is_active=True)
        db.add(d)
        db.flush()
    else:
        d.kind = kind
        d.label = label
        d.desc = desc
        d.is_active = True
    return d

def upsert_exercise(db, *, kind: str, domain_id: int, slug: str, ex: dict, source_id: int):
    e = db.scalar(select(Exercise).where(Exercise.kind == kind, Exercise.slug == slug))
    if not e:
        e = Exercise(kind=kind, domain_id=domain_id, slug=slug, label=ex.get("label", slug))
        db.add(e)
        db.flush()

    e.domain_id = domain_id
    e.label = ex.get("label", slug)
    e.minutes_default = int(ex.get("minutes_default", 8))
    e.notes = ex.get("notes")
    e.how_to = ex.get("how_to")
    e.measurement = ex.get("measurement")
    e.common_mistakes = ex.get("common_mistakes")

    score = ex.get("score", {}) or {}
    e.score_type = score.get("type", "none")
    e.score_prompt = score.get("prompt")

    e.difficulty_level = int(ex.get("difficulty_level", 1))
    e.prereq = ex.get("prereq")
    e.is_active = True
    e.source_id = source_id
    return e

def main():
    brain_domains = load_json(FILES["brain_domains"]).get("domains", [])
    cognitive_ex = load_json(FILES["cognitive_ex"]).get("domains", {})
    mental_cfg = load_json(FILES["mental"])
    physical_cfg = load_json(FILES["physical"])

    with SessionLocal() as db:
        src = db.scalar(select(ContentSource).where(ContentSource.name == "Default Pack"))
        if not src:
            src = ContentSource(name="Default Pack", type="local_json", uri=str(DATA_ROOT), trust_level="trusted")
            db.add(src)
            db.flush()

        # domains
        for d in brain_domains:
            upsert_domain(db, "cognitive", d["id"], d.get("label", d["id"]), d.get("desc"))

        for d in mental_cfg.get("domains", []):
            upsert_domain(db, "mental", d["id"], d.get("label", d["id"]), d.get("desc"))

        for d in physical_cfg.get("domains", []):
            upsert_domain(db, "physical", d["id"], d.get("label", d["id"]), d.get("desc"))

        # exercises - cognitive
        for domain_slug, ex_list in cognitive_ex.items():
            dom = db.scalar(select(Domain).where(Domain.kind == "cognitive", Domain.slug == domain_slug))
            if not dom:
                raise RuntimeError(f"Cognitive domain missing in DB: {domain_slug}")
            for ex in ex_list:
                upsert_exercise(db, kind="cognitive", domain_id=dom.id, slug=ex["id"], ex=ex, source_id=src.id)

        # exercises - mental
        for domain_slug, ex_list in mental_cfg.get("exercises", {}).items():
            dom = db.scalar(select(Domain).where(Domain.kind == "mental", Domain.slug == domain_slug))
            if not dom:
                raise RuntimeError(f"Mental domain missing in DB: {domain_slug}")
            for ex in ex_list:
                upsert_exercise(db, kind="mental", domain_id=dom.id, slug=ex["id"], ex=ex, source_id=src.id)

        # exercises - physical
        for domain_slug, ex_list in physical_cfg.get("exercises", {}).items():
            dom = db.scalar(select(Domain).where(Domain.kind == "physical", Domain.slug == domain_slug))
            if not dom:
                raise RuntimeError(f"Physical domain missing in DB: {domain_slug}")
            for ex in ex_list:
                upsert_exercise(db, kind="physical", domain_id=dom.id, slug=ex["id"], ex=ex, source_id=src.id)

        db.commit()
        print("Seed complete.")

if __name__ == "__main__":
    main()
