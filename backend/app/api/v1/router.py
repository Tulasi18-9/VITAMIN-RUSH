"""Each feature adds its own router here."""

from fastapi import APIRouter, Depends

from app.api.deps import check_origin
from app.api.v1 import assistant, auth, foods, health, meals, profile, reports, scanner, tracking

api_router = APIRouter(dependencies=[Depends(check_origin)])
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(foods.router)
api_router.include_router(reports.router)
api_router.include_router(meals.router)
api_router.include_router(assistant.router)
api_router.include_router(scanner.router)
api_router.include_router(tracking.router)
