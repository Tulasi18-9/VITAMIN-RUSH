"""A daily guide for healthy adults, worked out from the profile. It keeps weight steady and is never a weight-loss target.

Calories: Mifflin-St Jeor resting energy (1990, tested on people aged 19 to 78) times an activity level.
The activity levels sit inside the FAO/WHO/UNU 2004 ranges, and 1.4 and 1.8 are the ones used for India.
Protein, iron and calcium: ICMR-NIN 2020 recommended amounts. https://www.nin.res.in/rdabook/brief_note.pdf
"""

from typing import NamedTuple

MIN_AGE, MAX_AGE = 19, 78
ACTIVITY = {"low": 1.4, "light": 1.6, "moderate": 1.8, "high": 2.0}
SPREAD = 0.1  # people of the same size differ, so a range is more honest than one number
LOWEST_ENERGY = 1200  # below this we give no number, because eating so little needs a professional's advice
PROTEIN_PER_KG = 0.83
CALCIUM = 1000
IRON = {"male": 19, "female": 29}
IRON_MAX_AGE_FEMALE = 50  # the figure for women covers monthly blood loss, and there is none for later

QUESTIONS = {"age": "age", "gender": "gender", "weight_kg": "weight", "height_cm": "height", "activity_level": "usual day"}
CAVEAT = (
    "This is an estimate for healthy adults to keep a steady weight. It does not cover pregnancy, breastfeeding or health conditions "
    "such as diabetes or kidney disease. In those cases, ask a doctor or dietitian what is right for you."
)


class Guide(NamedTuple):
    energy_low: int
    energy_high: int
    protein: int
    calcium: int
    iron: int | None


def _energy(gender: str, profile) -> float:
    resting = 10 * profile.weight_kg + 6.25 * profile.height_cm - 5 * profile.age + (5 if gender == "male" else -161)
    return resting * ACTIVITY[profile.activity_level]


def daily_guide(profile) -> tuple[Guide | None, str]:
    """Returns the guide and its caveat, or None and the reason there is no guide."""
    missing = [label for field, label in QUESTIONS.items() if getattr(profile, field) is None]
    if missing:
        names = missing[0] if len(missing) == 1 else f"{', '.join(missing[:-1])} and {missing[-1]}"
        return None, f"Add your {names} to see your daily guide."
    if not MIN_AGE <= profile.age <= MAX_AGE:
        return None, f"The daily guide only covers ages {MIN_AGE} to {MAX_AGE}. A doctor or dietitian can say what suits other ages."
    # The formula only knows two sexes. For anyone else the range covers both.
    results = [_energy(g, profile) for g in (("female", "male") if profile.gender == "other" else (profile.gender,))]
    if min(results) < LOWEST_ENERGY:
        return None, "Your answers give an unusually low number, so we do not show one. Check them, or ask a doctor or dietitian."
    low, high = (int(round(value / 50) * 50) for value in (min(results) * (1 - SPREAD), max(results) * (1 + SPREAD)))
    iron = None if profile.gender == "female" and profile.age > IRON_MAX_AGE_FEMALE else IRON.get(profile.gender)
    return Guide(max(low, LOWEST_ENERGY), high, round(PROTEIN_PER_KG * profile.weight_kg), CALCIUM, iron), CAVEAT
