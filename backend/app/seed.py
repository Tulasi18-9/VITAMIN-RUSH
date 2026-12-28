"""Loads data/foods.json into the database. Safe to run again: python -m app.seed"""

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import ROOT_DIR
from app.database import SessionLocal
from app.models import FoodItem, FoodNutrient


def set_nutrients(food: FoodItem, amounts: dict[str, float]) -> None:
    current = {row.nutrient: row for row in food.nutrients}
    for name, amount in amounts.items():
        if name in current:
            current[name].amount = amount
        else:
            food.nutrients.append(FoodNutrient(nutrient=name, amount=amount))
    for name, row in current.items():
        if name not in amounts:
            food.nutrients.remove(row)


def seed_foods(db: Session) -> int:
    rows = json.loads((ROOT_DIR / "data/foods.json").read_text(encoding="utf8"))
    existing = {(f.source, f.source_id): f for f in db.scalars(select(FoodItem))}
    for row in rows:
        amounts = row.pop("nutrients")
        food = existing.get((row["source"], row["source_id"]))
        if food is None:
            food = FoodItem()
            db.add(food)
        for field, value in row.items():
            setattr(food, field, value)
        set_nutrients(food, amounts)
    db.commit()
    return len(rows)


if __name__ == "__main__":
    with SessionLocal() as session:
        print(f"Food database ready: {seed_foods(session)} foods")
