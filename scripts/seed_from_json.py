# db/seed/seed_exercises.py
from __future__ import annotations

from sqlalchemy import select
from app_old.db.engine import SessionLocal
from app_old.db.models import Domain, Exercise

from scripts.seed_exercises import DOMAINS_SEED, EXERCISES_SEED

def upsert_domain(db, kind: str, slug: str, label: str) -> Domain:
    dom = db.scalar(select(Domain).where(Domain.kind == kind, Domain.slug == slug))
    if dom:
        # update label if changed
        if getattr(dom, "label", None) != label and hasattr(dom, "label"):
            dom.label = label
        if hasattr(dom, "is_active"):
            dom.is_active = True
        return dom

    dom = Domain(kind=kind, slug=slug)
    if hasattr(dom, "label"):
        dom.label = label
    if hasattr(dom, "is_active"):
        dom.is_active = True
    db.add(dom)
    db.flush()
    return dom


def upsert_exercise(db, dom: Domain, payload: dict) -> Exercise:
    kind = payload["kind"]
    slug = payload["slug"]

    # ✅ HARD GUARANTEE: label cannot be NULL
    label = payload.get("label")
    if label is None or str(label).strip() == "":
        label = slug.replace("-", " ").title()
    payload["label"] = label

    # normalize other nullable fields (optional but good)
    if payload.get("notes") is None:
        payload["notes"] = ""
    if payload.get("measurement") is None:
        payload["measurement"] = ""
    if payload.get("how_to") is None:
        payload["how_to"] = []
    if payload.get("common_mistakes") is None:
        payload["common_mistakes"] = []

    ex = db.scalar(select(Exercise).where(Exercise.kind == kind, Exercise.slug == slug))
    if not ex:
        ex = Exercise(kind=kind, slug=slug, domain_id=dom.id, label=payload["label"])
        db.add(ex)
        db.flush()  # now safe: label is set
    else:
        # if existing row somehow has empty label (shouldn't), fix it
        if getattr(ex, "label", None) in (None, ""):
            ex.label = payload["label"]

    # common fields (defensive: only set if column exists)
    for k_src, k_col in [
        ("label", "label"),
        ("minutes_default", "minutes_default"),
        ("notes", "notes"),
        ("measurement", "measurement"),
        ("difficulty_level", "difficulty_level"),
    ]:
        if k_src in payload and hasattr(ex, k_col):
            setattr(ex, k_col, payload[k_src])

    if "how_to" in payload and hasattr(ex, "how_to"):
        ex.how_to = payload["how_to"]

    if "common_mistakes" in payload and hasattr(ex, "common_mistakes"):
        ex.common_mistakes = payload["common_mistakes"]

    if "tags" in payload and hasattr(ex, "tags"):
        ex.tags = payload["tags"]

    if hasattr(ex, "is_active"):
        ex.is_active = True

    if hasattr(ex, "domain_id"):
        ex.domain_id = dom.id

    return ex



def main():

    with SessionLocal() as db:
        # 1) domains
        dom_map: dict[tuple[str,str], Domain] = {}
 
        for d in DOMAINS_SEED:

            dom = upsert_domain(db, d["kind"], d["slug"], d["label"])
            dom_map[(d["kind"], d["slug"])] = dom

        # 2) exercises

        for i, p in enumerate(EXERCISES_SEED):
            if i % 20 == 0:
                 print("seed: at", i)
            
            key = (p["kind"], p["domain"])
            print ("afterkey")
            print (f"looking up domain for exercise slug={p['slug']} kind={p['kind']} domain={p['domain']} with key={key}") 
            dom = dom_map.get(key)
            print (f"processing exercise slug={p['slug']} kind={p['kind']} domain={p['domain']} -> found dom={dom}")
            if not dom:
                print(f"Warning: domain not found for exercise kind={p['kind']} domain={p['domain']}; auto-creating")
                # auto-create if domain not in DOMAINS_SEED
                dom = upsert_domain(db, p["kind"], p["domain"], p["domain"].title())
                dom_map[key] = dom

            upsert_exercise(db, dom, p)
            print(f"processed exercise slug={p['slug']} kind={p['kind']} domain={p['domain']}")
        db.commit()
        print(f"Seeded domains={len(dom_map)} exercises={len(EXERCISES_SEED)}")

if __name__ == "__main__":
    main()

