import argparse
import os
from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_engine
from app.models import User
from app.security import hash_password
from scripts.import_products import read_products, import_products

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description='Migrate schema and optionally import products')
    parser.add_argument('--file', type=Path, default=ROOT / 'data/products.json')
    parser.add_argument('--schema-only', action='store_true')
    parser.add_argument('--update-existing', action='store_true')
    args = parser.parse_args()
    products = [] if args.schema_only else read_products(args.file)
    config = Config(str(ROOT / 'alembic.ini'))
    command.upgrade(config, 'head')
    if args.schema_only:
        print('Schema is up to date')
        return
    username = os.environ['ADMIN_USERNAME']
    password = os.environ['ADMIN_PASSWORD']
    if not username or ':' in username or not username.isascii() or len(username) > 100 or not password.isascii() or len(password) < 12:
        raise ValueError('Set an ASCII username (1-100 characters, no colon) and an ASCII password of at least 12 characters')
    with Session(get_engine()) as db, db.begin():
        user = db.scalar(select(User).where(User.username == username))

        if user is None:
            db.add(User(
                username=username,
                password_hash=hash_password(password)
            ))
            print(f"User '{username}' created")
        else:
            user.password_hash = hash_password(password)
            print(f"User '{username}' password updated")
        result = import_products(db, products, update=args.update_existing)
    print(f'Catalog: {result}')


if __name__ == '__main__':
    main()
