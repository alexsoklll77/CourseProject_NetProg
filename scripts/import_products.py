import json
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.validation import validate_unique
from app.models import Item
from app.schemas import ItemData
from decimal import Decimal
from random import Random


USD_RATE = Decimal('42')

SPEC_KEYS = {
    'switches': {
        'RJ-45 ports',
        'Switching capacity in gigabits per second (Gbps)',
        'Power dedicated to PoE',
        'DRAM',
        'Fan (number)',
    },
    'routers': {
        'Console',
        'Software',
        'Inline PoE',
    },
    'access-points': {
        'Стандарт',
        'Wi-Fi стандарти',
        'Порти',
        'Інтерфейси',
        'Максимальна швидкість',
        'Живлення',
    },
    'firewalls': {
        'Форм-фактор (одиниці стійки)',
        'Додаткові інтерфейси',
        'Максимальна кількість одночасних сесій з AVC',
        'Пропускна здатність міжмережевого екрану з stateful inspection',
    },
    'transceivers': {
        'Форм-фактор',
        'Тип кабелю',
        'Довжина хвилі',
        'Максимальна відстань',
        'Швидкість передачі',
    },
}


def normalize_product(product: ItemData) -> ItemData:
    data = product.model_dump()

    allowed = SPEC_KEYS.get(product.category, set())

    data['specifications'] = {
        key: value
        for key, value in product.specifications.items()
        if key in allowed and 0 < len(value.strip()) <= 200
    }

    if product.price_uah is None:
        source_price = product.source_sale_price

        if source_price is None:
            source_price = product.source_list_price

        if source_price is not None and product.source_currency == 'USD':
            price = source_price * USD_RATE

        elif source_price is not None and product.source_currency == 'UAH':
            price = source_price

        else:
            price = Decimal(
                Random(product.sku).randrange(10000, 45001, 100)
            )

        data['price_uah'] = price.quantize(Decimal('0.01'))

    return ItemData.model_validate(data)


def read_products(path: Path) -> list[ItemData]:
    raw = json.loads(path.read_text(encoding='utf-8'))

    if not isinstance(raw, list):
        raise ValueError('Catalog must be a JSON array')

    products = [
        normalize_product(ItemData.model_validate(item))
        for item in raw
    ]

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
                if key in {'price_uah', 'stock'} and value is None:
                    continue
                setattr(existing, key, value)
            counts['updated'] += 1
        else:
            counts['skipped'] += 1
    return counts
