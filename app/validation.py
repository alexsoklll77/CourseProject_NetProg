from collections.abc import Iterable
from app.schemas import ItemData


def validate_unique(items: Iterable[ItemData]) -> None:
    skus, slugs = set(), set()
    for item in items:
        if item.sku in skus or item.slug in slugs:
            raise ValueError('Duplicate SKU or slug in batch')
        skus.add(item.sku)
        slugs.add(item.slug)


def validate_batch_ids(ids: list[int]) -> None:
    if not ids or len(ids) > 100 or len(ids) != len(set(ids)):
        raise ValueError('Provide 1-100 distinct item IDs')
