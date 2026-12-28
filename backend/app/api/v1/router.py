"""Each feature adds its own router here."""

from fastapi import APIRouter, Depends

from app.api.deps import check_origin
from app.api.v1 import auth, foods, health, profile, reports

api_router = APIRouter(dependencies=[Depends(check_origin)])
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(foods.router)
api_router.include_router(reports.router)
