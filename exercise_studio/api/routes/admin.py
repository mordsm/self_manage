from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = BASE_DIR / "admin" / "templates"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter(tags=["admin"])


@router.get("/admin/exercises", response_class=HTMLResponse)
def admin_exercises(request: Request):
    return templates.TemplateResponse(
        "admin_exercises.html",
        {"request": request},
    )


@router.get("/admin/exercises/create", response_class=HTMLResponse)
def admin_create_exercise(request: Request):
    return templates.TemplateResponse(
        "admin_create_exercise.html",
        {"request": request},
    )