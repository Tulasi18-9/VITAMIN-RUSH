"""Looks up packaged products by barcode. Data: Open Food Facts, Open Database License."""

import math
import ssl
from datetime import UTC, datetime, timedelta

import httpx
import truststore
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.nutrients import NUTRIENTS
from app.models import FoodItem
from app.schemas.common import clean_text
from app.seed import set_nutrients
from app.services.foods import PACKAGED

URL = "https://world.openfoodfacts.org/api/v2/product/{code}.json"
FIELDS = "product_name,brands,nutriments,allergens_tags,traces_tags,ingredients_analysis_tags,image_front_small_url"
KEEP_FOR = timedelta(days=30)
GRAMS_TO = {"g": 1, "mg": 1_000, "µg": 1_000_000}
ALLERGENS = {
    "en:milk": "milk", "en:eggs": "egg", "en:peanuts": "peanut", "en:nuts": "tree nut", "en:gluten": "wheat",
    "en:soybeans": "soy", "en:sesame-seeds": "sesame", "en:mustard": "mustard", "en:fish": "fish",
    "en:crustaceans": "shellfish", "en:molluscs": "shellfish",
}


class ProductNotFoundError(Exception):
    pass


class LookupUnavailableError(Exception):
    pass


def read_nutrients(raw: dict) -> dict[str, float]:
    """Uses only values printed on the pack, per 100 g. Impossible numbers are treated as missing."""
    amounts = {}
    for nutrient in NUTRIENTS:
        value = raw.get(f"{nutrient.off}_100g")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            continue
        if 0 <= value <= (900 if nutrient.id == "energy" else 100):
            amounts[nutrient.id] = value * GRAMS_TO.get(nutrient.unit, 1)
    return amounts


def _read_diet(tags: list[str]) -> str | None:
    if "en:vegan" in tags:
        return "vegan"
    if "en:vegetarian" in tags:
        return "eggetarian"  # their "vegetarian" allows egg
    return "non_vegetarian" if "en:non-vegetarian" in tags else None


def fetch_product(code: str) -> dict:
    try:
        # Uses the computer's own trusted certificates, so it also works behind office networks.
        context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        response = httpx.get(
            URL.format(code=code), params={"fields": FIELDS}, timeout=10, verify=context,
            headers={"User-Agent": "VitaminRush/0.3"},
        )
        if response.status_code != 404:
            response.raise_for_status()
        data = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise LookupUnavailableError from exc
    product = data.get("product") if isinstance(data, dict) else None
    if not product:
        raise ProductNotFoundError
    return product


def find_product(db: Session, code: str) -> FoodItem:
    query = select(FoodItem).where(FoodItem.source == PACKAGED, FoodItem.source_id == code)
    saved = db.scalar(query)
    if saved and saved.updated_at > datetime.now(UTC) - KEEP_FOR:
        return saved
    try:
        product = fetch_product(code)
    except LookupUnavailableError:
        if saved:
            return saved
        raise
    try:
        name = clean_text(product.get("product_name") or "")[:200]
        brand = clean_text(product.get("brands") or "")[:200]
    except ValueError:
        name = brand = ""
    if not name:
        raise ProductNotFoundError
    image = product.get("image_front_small_url") or ""
    tags = (product.get("allergens_tags") or []) + (product.get("traces_tags") or [])
    values = {
        "name": name, "description": brand or name, "category": "packaged",
        "diet": _read_diet(product.get("ingredients_analysis_tags") or []),
        "allergens": sorted({ALLERGENS[t] for t in tags if t in ALLERGENS}),
        "serving_grams": 100, "serving_label": "100 g",
        "image_url": image if image.startswith("https://images.openfoodfacts.org/") else None,
        "updated_at": datetime.now(UTC),
    }
    # Two people can look up the same new barcode at once, so let the database settle it.
    db.execute(
        insert(FoodItem).values(source=PACKAGED, source_id=code, **values)
        .on_conflict_do_update(index_elements=["source", "source_id"], set_=values)
    )
    food = db.scalars(query.execution_options(populate_existing=True)).one()
    set_nutrients(food, read_nutrients(product.get("nutriments") or {}))
    db.commit()
    return food
