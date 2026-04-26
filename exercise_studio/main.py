from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from training_runtime.api.routes import today, session
from exercise_studio.api.routes import admin, exercises, exports, imports, media

# add these only if they exist
from training_runtime.api.routes import today, session, logs, stats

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

#app.include_router(logs.router)
#app.include_router(stats.router)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/static/index.html")