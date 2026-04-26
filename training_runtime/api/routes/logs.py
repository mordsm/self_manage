from fastapi import APIRouter

router = APIRouter(tags=["logs"])

@router.get("/api/logs/health")
def logs_health():
    return {"status": "ok"}