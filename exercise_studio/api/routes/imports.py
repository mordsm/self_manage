from typing import Optional
from urllib.parse import parse_qs, quote, urlparse
from urllib.request import urlopen
import json
import re

from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

import csv
import io

from app_old.db.engine import SessionLocal
from app_old.db.models import Domain, Exercise, ExerciseMedia

router = APIRouter(tags=["imports"])


class YouTubeExerciseImport(BaseModel):
    youtube_url: str
    kind: str = Field(..., pattern="^(cognitive|mental|physical)$")
    domain_slug: str
    label: Optional[str] = None
    minutes_default: int = Field(default=5, ge=1, le=240)
    difficulty_level: int = Field(default=1, ge=1, le=10)
    notes: Optional[str] = None


def _youtube_video_id(url: str) -> Optional[str]:
    parsed = urlparse(url.strip())
    host = parsed.netloc.lower().replace("www.", "")
    if host == "youtu.be":
        return parsed.path.strip("/").split("/")[0] or None
    if host in {"youtube.com", "m.youtube.com", "music.youtube.com"}:
        if parsed.path == "/watch":
            return parse_qs(parsed.query).get("v", [None])[0]
        if parsed.path.startswith("/shorts/") or parsed.path.startswith("/embed/"):
            return parsed.path.strip("/").split("/")[1]
    return None


def _slugify(value: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return text[:80] or "youtube-exercise"


def _unique_slug(db, kind: str, base_slug: str) -> str:
    slug = base_slug
    counter = 2
    while db.scalar(select(Exercise).where(Exercise.kind == kind, Exercise.slug == slug)):
        suffix = f"-{counter}"
        slug = f"{base_slug[:120 - len(suffix)]}{suffix}"
        counter += 1
    return slug


def _youtube_title(url: str, fallback: str) -> str:
    oembed_url = f"https://www.youtube.com/oembed?format=json&url={quote(url, safe='')}"
    try:
        with urlopen(oembed_url, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))
            title = str(data.get("title") or "").strip()
            return title or fallback
    except Exception:
        return fallback


@router.post("/api/exercises/import/youtube")
def import_youtube_exercise(req: YouTubeExerciseImport):
    video_id = _youtube_video_id(req.youtube_url)
    if not video_id:
        raise HTTPException(status_code=400, detail="unsupported_youtube_url")

    canonical_url = f"https://www.youtube.com/watch?v={video_id}"
    fallback_title = req.label or f"YouTube exercise {video_id}"
    title = req.label or _youtube_title(canonical_url, fallback_title)

    with SessionLocal() as db:
        dom = db.scalar(select(Domain).where(Domain.slug == req.domain_slug))
        if not dom:
            dom = Domain(
                kind=req.kind,
                slug=req.domain_slug,
                label=req.domain_slug.replace("_", " ").title(),
                is_active=True,
            )
            db.add(dom)
            db.flush()

        slug = _unique_slug(db, req.kind, _slugify(title))
        ex = Exercise(
            kind=req.kind,
            domain_id=dom.id,
            slug=slug,
            label=title,
            minutes_default=req.minutes_default,
            difficulty_level=req.difficulty_level,
            notes=req.notes or f"Imported from YouTube: {canonical_url}",
            how_to=[],
            measurement=None,
            common_mistakes=[],
            score_type="none",
            score_prompt=None,
            is_active=True,
        )
        db.add(ex)
        db.flush()
        db.add(
            ExerciseMedia(
                exercise_id=ex.id,
                media_type="video",
                title=title,
                url=canonical_url,
                is_local=False,
            )
        )
        db.commit()
        db.refresh(ex)

        return {
            "id": ex.id,
            "slug": ex.slug,
            "label": ex.label,
            "kind": ex.kind,
            "domain_slug": dom.slug,
            "youtube_url": canonical_url,
        }


@router.post("/api/exercises/import")
async def import_exercises(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    content = await file.read()

    try:
        decoded = content.decode("utf-8")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid file encoding")

    reader = csv.DictReader(io.StringIO(decoded))

    created = 0
    updated = 0

    with SessionLocal() as db:
        for row in reader:
            slug = row.get("slug")
            if not slug:
                continue

            existing = db.scalar(
                select(Exercise).where(Exercise.slug == slug)
            )

            if existing:
                # UPDATE
                existing.kind = row.get("kind")
                existing.label = row.get("label")
                existing.minutes_default = _to_int(row.get("minutes_default"))
                existing.difficulty_level = row.get("difficulty")
                existing.notes = row.get("notes")

                updated += 1
            else:
                # CREATE
                ex = Exercise(
                    slug=slug,
                    kind=row.get("kind"),
                    label=row.get("label"),
                    minutes_default=_to_int(row.get("minutes_default")),
                    difficulty_level=row.get("difficulty"),
                    notes=row.get("notes"),
                )
                db.add(ex)
                created += 1

        db.commit()

    return {
        "status": "ok",
        "created": created,
        "updated": updated,
    }


def _to_int(value):
    try:
        return int(value) if value else None
    except Exception:
        return None
