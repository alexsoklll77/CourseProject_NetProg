from typing import Annotated
from fastapi import FastAPI, Depends, HTTPException, Response
from sqlalchemy import select, delete, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Item, User
from app.schemas import ItemData, ItemRead, BulkUpdate
from app.security import current_user
from app.validation import validate_unique, validate_batch_ids

app = FastAPI(title='NetStore Catalog API', version='1.0.0')
DB = Annotated[Session, Depends(get_db)]
Authenticated = Annotated[User, Depends(current_user)]


def commit(db: Session):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, 'Conflicting SKU, slug or database constraint') from exc


def find_item(db: Session, item_id: int) -> Item:
    item = db.get(Item, item_id)
    if item is None:
        raise HTTPException(404, 'Item not found')
    return item


def replace_item(item: Item, data: ItemData):
    for key, value in data.model_dump().items():
        setattr(item, key, value)


@app.get('/')
def index(user: Authenticated):
    return {'service': 'NetStore API', 'version': '1.0.0', 'user': user.username}


@app.get('/health')
def health(db: DB):
    try:
        db.execute(text('SELECT 1'))
    except SQLAlchemyError as exc:
        raise HTTPException(503, 'Database unavailable') from exc
    return {'status': 'ok'}


@app.get('/items', response_model=list[ItemRead])
def list_items(db: DB, user: Authenticated):
    return db.scalars(select(Item).order_by(Item.id)).all()


@app.post('/items', response_model=ItemRead, status_code=201)
def create_item(data: ItemData, db: DB, user: Authenticated):
    item = Item(**data.model_dump())
    db.add(item)
    commit(db)
    db.refresh(item)
    return item


@app.put('/items', response_model=list[ItemRead])
def update_items(data: list[BulkUpdate], db: DB, user: Authenticated):
    ids = [entry.id for entry in data]
    try:
        validate_batch_ids(ids)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    try:
        validate_unique(entry.item for entry in data)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    items = [find_item(db, entry.id) for entry in data]
    for item, entry in zip(items, data):
        replace_item(item, entry.item)
    commit(db)
    return items


@app.delete('/items', status_code=204)
def clear_items(db: DB, user: Authenticated, confirm: bool = False):
    if not confirm:
        raise HTTPException(400, 'Pass confirm=true to delete the catalog')
    db.execute(delete(Item))
    commit(db)
    return Response(status_code=204)


@app.get('/items/{item_id}', response_model=ItemRead)
def get_item(item_id: int, db: DB, user: Authenticated):
    return find_item(db, item_id)


@app.put('/items/{item_id}', response_model=ItemRead)
def update_item(item_id: int, data: ItemData, db: DB, user: Authenticated):
    item = find_item(db, item_id)
    replace_item(item, data)
    commit(db)
    db.refresh(item)
    return item


@app.delete('/items/{item_id}', status_code=204)
def delete_item(item_id: int, db: DB, user: Authenticated):
    db.delete(find_item(db, item_id))
    commit(db)
    return Response(status_code=204)
