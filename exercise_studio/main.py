from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from training_runtime.api.routes import assessment_insights, today, session, profile, training, miniapp
from exercise_studio.api.routes import admin, exercises, exports, imports, media

# add these only if they exist
from training_runtime.api.routes import logs, stats

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

ADMIN_STATIC_DIR = BASE_DIR / "admin" / "static"
ADMIN_TEMPLATES_DIR = BASE_DIR / "admin" / "templates"
TRAINING_STATIC_DIR = PROJECT_ROOT / "training_runtime" / "web" / "static"

if not ADMIN_STATIC_DIR.exists():
    raise RuntimeError(f"Admin static directory not found: {ADMIN_STATIC_DIR}")

if not ADMIN_TEMPLATES_DIR.exists():
    raise RuntimeError(f"Admin templates directory not found: {ADMIN_TEMPLATES_DIR}")

if not TRAINING_STATIC_DIR.exists():
    raise RuntimeError(f"Training static directory not found: {TRAINING_STATIC_DIR}")

app = FastAPI(title="self_manage")

# Browser timers can be throttled heavily when a tab is backgrounded, minimized,
# or the machine wakes from idle. Keep the active window comfortably above the
# 10 second heartbeat so the scheduler does not open duplicate exercise pages.
PAGE_ACTIVE_WINDOW_SECONDS = 300
_open_pages = {}


class PageStateUpdate(BaseModel):
    page_id: str
    is_open: bool = True


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _prune_page_state() -> None:
    now = _now()
    stale_page_ids = [
        page_id
        for page_id, last_seen in _open_pages.items()
        if (now - last_seen).total_seconds() > PAGE_ACTIVE_WINDOW_SECONDS
    ]
    for page_id in stale_page_ids:
        _open_pages.pop(page_id, None)


def _page_is_active() -> bool:
    _prune_page_state()
    return bool(_open_pages)


def _last_seen() -> datetime | None:
    _prune_page_state()
    return max(_open_pages.values(), default=None)


# user-facing app static
app.mount("/static", StaticFiles(directory=str(TRAINING_STATIC_DIR)), name="static")

# admin-only assets
app.mount("/admin/static", StaticFiles(directory=str(ADMIN_STATIC_DIR)), name="admin_static")

templates = Jinja2Templates(directory=str(ADMIN_TEMPLATES_DIR))

# exercise studio routers
app.include_router(admin.router)
app.include_router(exercises.router)
app.include_router(exports.router)
app.include_router(imports.router)
app.include_router(media.router)
app.include_router(today.router)
app.include_router(session.router)
app.include_router(profile.router)
app.include_router(assessment_insights.router)
app.include_router(training.router)
app.include_router(miniapp.router)

#app.include_router(logs.router)
#app.include_router(stats.router)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok"}


@app.get("/page-state", include_in_schema=False)
def page_state():
    last_seen = _last_seen()
    return {
        "is_open": _page_is_active(),
        "last_seen": last_seen.isoformat() if last_seen else None,
        "open_pages": len(_open_pages),
        "active_window_seconds": PAGE_ACTIVE_WINDOW_SECONDS,
    }


@app.post("/page-state", include_in_schema=False)
def update_page_state(payload: PageStateUpdate):
    if payload.is_open:
        _open_pages[payload.page_id] = _now()
    else:
        _open_pages.pop(payload.page_id, None)
    return page_state()
