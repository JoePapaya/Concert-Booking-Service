from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from api.container import Container
from api.dependencies import get_container

router = APIRouter(tags=["health"])


@router.get("/health")
def liveness():
    """Liveness probe: processen kører (bruges af Docker/Kubernetes/Azure)."""
    return {"status": "ok"}


@router.get("/health/ready")
def readiness(container: Container = Depends(get_container)):
    """Readiness probe: instansen kan betjene trafik (databasen svarer)."""
    try:
        container.health_check()
    except Exception:
        return JSONResponse(status_code=503, content={"status": "unavailable", "database": "down"})
    return {"status": "ok", "database": "up"}
