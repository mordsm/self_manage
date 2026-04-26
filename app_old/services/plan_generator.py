# app/services/plan_generator.py
from __future__ import annotations

from datetime import date, datetime, timedelta
import random
from sqlalchemy import select, func

from app_old.db.engine import SessionLocal
from app_old.db.models import Domain, Exercise, Plan, PlanItem

KIND_COG = "cognitive"
KIND_PHY = "physical"
KIND_MEN = "mental"


def _weighted_choice_least_used(rng: random.Random, domain_slugs: list[str], counts: dict[str, int]) -> str:
    weights = []
    for s in domain_slugs:
        c = counts.get(s, 0)
        weights.append(1.0 / (1.0 + c))
    return rng.choices(domain_slugs, weights=weights, k=1)[0]


def _pick_n_distinct_domains(rng: random.Random, domain_slugs: list[str], counts: dict[str, int], n: int) -> list[str]:
    chosen: list[str] = []
    pool = list(domain_slugs)
    while pool and len(chosen) < n:
        s = _weighted_choice_least_used(rng, pool, counts)
        chosen.append(s)
        pool.remove(s)
    return chosen


def _domain_counts_last_days(db, kind: str, days: int = 7) -> dict[str, int]:
    q = (
        select(Domain.slug, func.count(PlanItem.id))
        .join(PlanItem, PlanItem.domain_id == Domain.id)
        .join(Plan, Plan.id == PlanItem.plan_id)
        .where(Domain.kind == kind)
        .group_by(Domain.slug)
    )
    rows = db.execute(q).all()
    return {slug: int(cnt) for slug, cnt in rows}


def _pick_exercise_in_domain(rng: random.Random, exercises: list[Exercise]) -> Exercise:
    return rng.choice(exercises)


def _exercise_ids_last_days(db, kind: str, days: int) -> set[int]:
    since = date.today() - timedelta(days=days)
    rows = db.execute(
        select(PlanItem.exercise_id)
        .join(Plan)
        .where(
            PlanItem.kind == kind,
            Plan.plan_date >= since,
        )
    ).all()
    return {r[0] for r in rows}


def create_or_get_today_plan_db(
    plan_date: date,
    *,
    algorithm_version: str = "db_v1",
    seed: int | None = None,
    n_cognitive: int = 2,
    n_physical: int = 3,
    n_mental: int = 1,
    overwrite: bool = True,
    context_snapshot: dict | None = None,
):
    rng = random.Random(seed or int(plan_date.strftime("%Y%m%d")))

    with SessionLocal() as db:
        existing = db.scalar(select(Plan).where(Plan.plan_date == plan_date))
        if existing and not overwrite:
            db.refresh(existing)
            existing.items
            return existing

        if existing and overwrite:
            db.delete(existing)
            db.flush()

        cog_domains = db.scalars(select(Domain).where(Domain.kind == KIND_COG, Domain.is_active == True)).all()
        phy_domains = db.scalars(select(Domain).where(Domain.kind == KIND_PHY, Domain.is_active == True)).all()
        men_domains = db.scalars(select(Domain).where(Domain.kind == KIND_MEN, Domain.is_active == True)).all()

        if not cog_domains or not phy_domains or not men_domains:
            raise RuntimeError("Missing domains in DB (run seed_from_json first).")

        cog_counts = _domain_counts_last_days(db, KIND_COG, days=7)
        phy_counts = _domain_counts_last_days(db, KIND_PHY, days=7)
        men_counts = _domain_counts_last_days(db, KIND_MEN, days=7)

        cog_chosen = _pick_n_distinct_domains(rng, [d.slug for d in cog_domains], cog_counts, n_cognitive)
        phy_chosen = _pick_n_distinct_domains(rng, [d.slug for d in phy_domains], phy_counts, n_physical)
        men_chosen = _pick_n_distinct_domains(rng, [d.slug for d in men_domains], men_counts, n_mental)

        recent_ex_ids = {
            KIND_COG: _exercise_ids_last_days(db, KIND_COG, days=7),
            KIND_PHY: _exercise_ids_last_days(db, KIND_PHY, days=7),
            KIND_MEN: _exercise_ids_last_days(db, KIND_MEN, days=7),
        }

        def exercises_for(domain_slug: str, kind: str) -> list[Exercise]:
            dom = db.scalar(select(Domain).where(Domain.kind == kind, Domain.slug == domain_slug))
            exs = db.scalars(
                select(Exercise).where(
                    Exercise.kind == kind,
                    Exercise.domain_id == dom.id,
                    Exercise.is_active == True,
                    ~Exercise.id.in_(recent_ex_ids[kind]),
                )
            ).all()

            if not exs:
                exs = db.scalars(
                    select(Exercise).where(
                        Exercise.kind == kind,
                        Exercise.domain_id == dom.id,
                        Exercise.is_active == True,
                    )
                ).all()

            if not exs:
                raise RuntimeError(f"No active exercises for domain={domain_slug} kind={kind}")
            return exs

        items: list[PlanItem] = []
        order = 1

        for slug in cog_chosen:
            dom = db.scalar(select(Domain).where(Domain.kind == KIND_COG, Domain.slug == slug))
            ex = _pick_exercise_in_domain(rng, exercises_for(slug, KIND_COG))
            items.append(PlanItem(kind=KIND_COG, domain_id=dom.id, exercise_id=ex.id,
                                 minutes_planned=ex.minutes_default, order_index=order))
            order += 1

        for slug in phy_chosen:
            dom = db.scalar(select(Domain).where(Domain.kind == KIND_PHY, Domain.slug == slug))
            ex = _pick_exercise_in_domain(rng, exercises_for(slug, KIND_PHY))
            items.append(PlanItem(kind=KIND_PHY, domain_id=dom.id, exercise_id=ex.id,
                                 minutes_planned=ex.minutes_default, order_index=order))
            order += 1

        for slug in men_chosen:
            dom = db.scalar(select(Domain).where(Domain.kind == KIND_MEN, Domain.slug == slug))
            ex = _pick_exercise_in_domain(rng, exercises_for(slug, KIND_MEN))
            items.append(PlanItem(kind=KIND_MEN, domain_id=dom.id, exercise_id=ex.id,
                                 minutes_planned=ex.minutes_default, order_index=order))
            order += 1

        plan = Plan(
            plan_date=plan_date,
            algorithm_version=algorithm_version,
            context_snapshot=context_snapshot,
        )
        plan.items = items
        db.add(plan)
        db.commit()
        db.refresh(plan)

        for it in plan.items:
            it.domain
            it.exercise
        return plan