from sqlalchemy.orm import Session

from app.core.config import ROOT_DIR
from app.models import User
from app.schemas.scanner import Guess, ScanResult
from app.services.file_worker import UploadError, run_worker
from app.services.foods import curated_foods, to_summary

MAX_BYTES = 10 * 1024 * 1024
MODEL = ROOT_DIR / "data/food_model"
MIN_SCORE = 0.1  # photos of a cat and a laptop scored about 0.05
SURE_SCORE = 0.5
MESSAGES = {
    "no_model": "Photo recognition is not available on this server. Search for the food by name instead.",
    "too_big": "This picture is too large. Take a smaller photo and try again.",
    "unreadable": "We could not open this picture. It may be damaged.",
    "slow": "This picture took too long. Try again, or search for the food by name.",
}
# Dishes the model knows and the foods in our database that are the same, or the closest we have.
SAME = {
    "Idli": ["Idli"], "Samosa": ["Samosa"], "Sambar": ["Sambar"], "Pakora": ["Pakora"], "Upma": ["Upma"], "Puri": ["Puri"],
    "Omelette": ["Egg omelette"], "Chicken curry": ["Chicken curry"], "Palak paneer": ["Palak paneer"], "Barfi": ["Burfi"],
    "Hyderabadi biryani": ["Chicken biryani", "Vegetable biryani"], "White rice": ["White rice, cooked"], "Peanut butter": ["Peanut butter"],
}
CLOSEST = {
    "Rajma": ["Rajma, boiled"], "Chana masala": ["Chickpeas, boiled"], "Dal makhani": ["Dal"], "Dal bhat": ["Dal", "White rice, cooked"],
    "Aloo paratha": ["Paratha"], "Raita": ["Curd, plain"], "Dahi vada": ["Vada", "Curd, plain"], "Paneer tikka": ["Paneer"],
    "Sarson da saag": ["Mustard greens, cooked"], "Spaghetti": ["Pasta, cooked"], "Kheer": ["Firni"], "Baked potato": ["Potato, boiled"],
    "Chicken karahi": ["Chicken curry"], "Tandoori chicken": ["Chicken leg, roasted"], "Mughlai paratha": ["Paratha"],
    "Bhaji": ["Pakora"], "Bakwan": ["Pakora"], "Luchi": ["Puri"],
}


def scan(db: Session, user: User, data: bytes) -> ScanResult:
    if not (data.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")) or (data[:4] == b"RIFF" and data[8:12] == b"WEBP")):
        raise UploadError("Upload a JPG, PNG or WebP photo.", 415)
    profile = user.profile
    result = run_worker("photo_reader.py", MODEL / "food_v1.tflite", MODEL / "labels.csv", data=data, timeout=30)
    if "error" in result:
        raise UploadError(MESSAGES[result["error"]], 503 if result["error"] == "no_model" else 422)
    foods = {f.name: f for f in curated_foods(db)}
    guesses = []
    for name, score in result["guesses"]:
        if score < MIN_SCORE or score < result["background"]:
            continue
        found = SAME.get(name) or CLOSEST.get(name, [])
        guesses.append(Guess(
            label=name, confidence=score, exact=name in SAME, foods=[to_summary(foods[f], profile) for f in found if f in foods],
        ))
    return ScanResult(guesses=guesses, sure=bool(guesses) and guesses[0].confidence >= SURE_SCORE)
