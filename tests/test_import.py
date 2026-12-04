import json
from pathlib import Path
import pytest
from sqlalchemy import select
from app.models import Item
from app.schemas import ItemData
from scripts.import_products import read_products, import_products


def test_real_catalog(db):
    items=read_products(Path('data/products.json'))
    assert len(items)==30
    assert import_products(db,items)=={'inserted':30,'updated':0,'skipped':0}
    db.commit()
    assert import_products(db,items)=={'inserted':0,'updated':0,'skipped':30}
    assert len(db.scalars(select(Item)).all())==30
    assert all(
        x.price_uah is not None and x.price_uah > 0
        for x in items
    )

    assert all(
        0 < len(x.specifications) <= 6
        for x in items
    )

    assert all(
        len(value) <= 200
        for x in items
        for value in x.specifications.values()
    )

    assert read_products(Path('data/products.json')) == items

    assert all(
        x.price_uah == x.source_list_price * 42
        for x in items
        if x.source_list_price is not None
        and x.source_sale_price is None
    )


def test_update_preserves_shop_values(db,product):
    p=ItemData(**product)
    import_products(db,[p]); db.commit()
    assert import_products(db,[p.model_copy(update={'name':'New name','price_uah':None,'stock':None})],update=True)['updated']==1
    db.commit()
    row=db.scalar(select(Item))
    assert row.name=='New name' and row.stock==5 and row.price_uah==100


@pytest.mark.parametrize('raw', [{}, [{'sku':'invalid'}]])
def test_invalid_file(tmp_path,raw):
    p=tmp_path/'bad.json'; p.write_text(json.dumps(raw))
    with pytest.raises(ValueError):
        read_products(p)
