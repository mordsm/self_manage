# app/api/routes/domains.py
from fastapi import APIRouter
from sqlalchemy import select

from app_old.db.engine import SessionLocal
from app_old.db.models import Domain

router = APIRouter(tags=["domains"])

@router.get("/api/domains")
def list_domains():
    with SessionLocal() as db:
        q = select(Domain)
        if hasattr(Domain, "is_active"):
            q = q.where(Domain.is_active == True)
        rows = db.scalars(q).all()
        return [{"id": d.id, "kind": d.kind, "slug": d.slug, "label": getattr(d, "label", d.slug)} for d in rows]