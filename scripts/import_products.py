import json
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.validation import validate_unique
from app.models import Item
from app.schemas import ItemData


def read_products(path: Path) -> list[ItemData]:
    raw = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(raw, list):
        raise ValueError('Catalog must be a JSON array')
    products = [ItemData.model_validate(item) for item in raw]
    validate_unique(products)
    return products


def import_products(db: Session, products: list[ItemData], update: bool = False) -> dict:
    validate_unique(products)
    counts = {'inserted': 0, 'updated': 0, 'skipped': 0}
    for product in products:
        existing = db.scalar(select(Item).where(Item.sku == product.sku))
        if existing is None:
            db.add(Item(**product.model_dump()))
            counts['inserted'] += 1
        elif update:
            for key, value in product.model_dump().items():
                # Preserve previously supplied shop prices and stock when source is unknown.
                if key in {'price_uah', 'stock'} and value is None:
                    continue
                setattr(existing, key, value)
            counts['updated'] += 1
        else:
            counts['skipped'] += 1
    return counts
