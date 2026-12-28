from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.needs import daily_guide
from app.models import FoodAllergy, HealthProfile, User
from app.schemas.profile import DailyGuide, ProfileRead, ProfileUpdate

PLAIN_FIELDS = ("age", "gender", "weight_kg", "height_cm", "diet", "activity_level", "weekly_budget_inr", "restrictions", "goals")


def read_profile(user: User) -> ProfileRead:
    profile = user.profile
    guide, note = daily_guide(profile)
    return ProfileRead(
        full_name=user.full_name,
        email=user.email,
        allergies=sorted(allergy.name for allergy in profile.allergies),
        is_complete=profile.is_complete,
        guide=DailyGuide(**guide._asdict()) if guide else None,
        guide_note=note,
        **{field: getattr(profile, field) for field in PLAIN_FIELDS},
    )


def update_profile(db: Session, user: User, data: ProfileUpdate) -> ProfileRead:
    # Lock the row so two saves at once cannot mix their allergy lists.
    profile = db.scalars(
        select(HealthProfile)
        .where(HealthProfile.user_id == user.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one()
    db.refresh(profile, ["allergies"])
    user.full_name = data.full_name
    for field in PLAIN_FIELDS:
        setattr(profile, field, getattr(data, field))
    existing = {allergy.name: allergy for allergy in profile.allergies}
    profile.allergies = [existing.get(name) or FoodAllergy(name=name) for name in data.allergies]
    db.commit()
    return read_profile(user)
