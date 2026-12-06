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
    max_difficulty: int | None = None,
    excluded_kinds: list[str] | set[str] | tuple[str, ...] | None = None,
    excluded_domains: list[str] | set[str] | tuple[str, ...] | None = None,
    required_measurement_terms: list[str] | set[str] | tuple[str, ...] | None = None,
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

        excluded_kind_set = {str(kind).lower() for kind in (excluded_kinds or [])}
        excluded_domain_set = {str(slug).lower() for slug in (excluded_domains or [])}
        required_measurement_term_set = {
            str(term).strip().lower()
            for term in (required_measurement_terms or [])
            if str(term).strip()
        }
        max_difficulty = int(max_difficulty) if max_difficulty is not None else None

        requested_kinds = [
            (KIND_COG, n_cognitive),
            (KIND_PHY, n_physical),
            (KIND_MEN, n_mental),
        ]

        chosen_domains: dict[str, list[str]] = {}
        for kind, count in requested_kinds:
            if kind in excluded_kind_set or count <= 0:
                chosen_domains[kind] = []
                continue

            domains = db.scalars(
                select(Domain)
                .join(Exercise, Exercise.domain_id == Domain.id)
                .where(
                    Domain.kind == kind,
                    Domain.is_active == True,
                    Exercise.kind == kind,
                    Exercise.is_active == True,
                    *( [Exercise.difficulty_level <= max_difficulty] if max_difficulty is not None else [] ),
                )
                .group_by(Domain.id)
            ).all()
            domains = [domain for domain in domains if domain.slug.lower() not in excluded_domain_set]

            if not domains:
                chosen_domains[kind] = []
                continue

            counts = _domain_counts_last_days(db, kind, days=7)
            chosen_domains[kind] = _pick_n_distinct_domains(
                rng,
                [domain.slug for domain in domains],
                counts,
                count,
            )

        if not any(chosen_domains.values()):
            raise RuntimeError("Your profile excludes all available domains for today's plan.")

        recent_ex_ids = {
            KIND_COG: _exercise_ids_last_days(db, KIND_COG, days=7),
            KIND_PHY: _exercise_ids_last_days(db, KIND_PHY, days=7),
            KIND_MEN: _exercise_ids_last_days(db, KIND_MEN, days=7),
        }

        def exercises_for(domain_slug: str, kind: str) -> list[Exercise]:
            dom = db.scalar(select(Domain).where(Domain.kind == kind, Domain.slug == domain_slug))
            conditions = [
                Exercise.kind == kind,
                Exercise.domain_id == dom.id,
                Exercise.is_active == True,
            ]
            if max_difficulty is not None:
                conditions.append(Exercise.difficulty_level <= max_difficulty)

            def matches_required_terms(exercise: Exercise) -> bool:
                if not required_measurement_term_set:
                    return True
                measurement = (exercise.measurement or "").lower()
                return all(term in measurement for term in required_measurement_term_set)

            exs = db.scalars(
                select(Exercise).where(
                    *conditions,
                    ~Exercise.id.in_(recent_ex_ids[kind]),
                )
            ).all()
            exs = [ex for ex in exs if matches_required_terms(ex)]

            if not exs:
                exs = db.scalars(
                    select(Exercise).where(
                        *conditions,
                    )
                ).all()
                exs = [ex for ex in exs if matches_required_terms(ex)]

            if not exs:
                return []
            return exs

        items: list[PlanItem] = []
        order = 1

        for kind, _count in requested_kinds:
            for slug in chosen_domains[kind]:
                dom = db.scalar(select(Domain).where(Domain.kind == kind, Domain.slug == slug))
                available_exercises = exercises_for(slug, kind)
                if not available_exercises:
                    continue
                ex = _pick_exercise_in_domain(rng, available_exercises)
                items.append(PlanItem(kind=kind, domain_id=dom.id, exercise_id=ex.id,
                                      minutes_planned=ex.minutes_default, order_index=order))
                order += 1

        if not items:
            raise RuntimeError("No active exercises match today's available domains and profile.")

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
