from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from training_runtime.services.user_profile import load_profile_settings, save_profile_settings


router = APIRouter(tags=["profile"])


class ProfileDTO(BaseModel):
    difficulty_level: int = Field(default=10, ge=1, le=10)
    excluded_kinds: list[str] = Field(default_factory=list)
    excluded_domains: list[str] = Field(default_factory=list)
    reading_mode: str = "steps"
    language: str = "he"


@router.get("/api/profile", response_model=ProfileDTO)
def get_profile():
    return load_profile_settings().to_dict()


@router.put("/api/profile", response_model=ProfileDTO)
def update_profile(req: ProfileDTO):
    return save_profile_settings(req.model_dump()).to_dict()
