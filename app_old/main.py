# app/main.py
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app_old.api.routes.today import router as today_router
from app_old.api.routes.session import router as session_router
from app_old.api.routes.domains import router as domains_router
from app_old.api.routes.exercises import router as exercises_router
from app_old.api.routes.export import router as export_router
from app_old.api.routes.exercise_media import router as exercise_media_router
from training_runtime.api.routes.mental_skills import router as mental_skills_router


app = FastAPI(title="Self Manage API")

ROOT = Path(__file__).resolve().parents[1]  # = self_manage
APP_DIR = ROOT / "app"                      # = self_manage/app

CANDIDATES = [
    ROOT / "training_runtime" / "web" / "static",
    ROOT / "app_old" / "web" / "static",
    APP_DIR / "web" / "static",   # ✅ your real location
    ROOT / "web" / "static",      # optional legacy
    ROOT / "static",
    APP_DIR / "static",
]

STATIC_DIR = next((p for p in CANDIDATES if p.exists() and p.is_dir()), None)
if not STATIC_DIR:
    raise RuntimeError(
        "Static directory not found. Tried:\n" +
        "\n".join(str(p) for p in CANDIDATES)
    )

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
print("STATIC_DIR =", STATIC_DIR)

app.include_router(today_router)
app.include_router(session_router)
app.include_router(domains_router)
app.include_router(exercises_router)
app.include_router(export_router)
app.include_router(exercise_media_router)
app.include_router(mental_skills_router)

@app.get("/")
def home():
    return RedirectResponse(url="/static/index.html")
