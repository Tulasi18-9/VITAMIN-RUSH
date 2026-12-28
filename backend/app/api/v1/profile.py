from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.profile import ProfileRead, ProfileUpdate
from app.services.profile import read_profile, update_profile

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("/me")
def get_my_profile(user: CurrentUser) -> ProfileRead:
    return read_profile(user)


@router.put("/me")
def put_my_profile(data: ProfileUpdate, user: CurrentUser, db: DbSession) -> ProfileRead:
    return update_profile(db, user, data)
