from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database import get_db
from app.schemas.health import HealthRead, ReadinessRead
from app.services.health import check_readiness

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", summary="Is the API running?")
def health() -> HealthRead:
    return HealthRead(version=get_settings().app_version)


@router.get("/ready", summary="Are the database and its migrations ready?", responses={503: {"model": ReadinessRead}})
def ready(response: Response, db: Annotated[Session, Depends(get_db)]) -> ReadinessRead:
    result = check_readiness(db)
    if result.status != "ready":
        response.status_code = 503
    return result
