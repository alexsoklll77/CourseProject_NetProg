import os
import pytest
from fastapi.testclient import TestClient
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from app.main import app
from app.database import get_db
from app.models import Base, User
from app.security import hash_password


@pytest.fixture(scope='session')
def engine(tmp_path_factory):
    url = os.getenv('TEST_DATABASE_URL') or f"sqlite:///{tmp_path_factory.mktemp('db') / 'test.db'}"
    if url == os.getenv('DATABASE_URL'):
        raise RuntimeError('Test database must be separate')
    parsed = make_url(url)
    if parsed.get_backend_name() != 'sqlite' and not (parsed.database or '').endswith('_test'):
        raise RuntimeError('Explicit test database name must end with _test')
    eng = create_engine(url)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv('DATABASE_URL', url)
        command.upgrade(Config('alembic.ini'), 'head')
    yield eng
    Base.metadata.drop_all(eng)
    with eng.begin() as connection:
        connection.execute(text('DROP TABLE IF EXISTS alembic_version'))
    eng.dispose()


@pytest.fixture
def db(engine):
    with Session(engine) as session:
        from sqlalchemy import delete
        from app.models import Item
        session.execute(delete(Item))
        session.execute(delete(User))
        session.commit()
        yield session


@pytest.fixture
def client(db, engine):
    db.add(User(username='admin', password_hash=hash_password('test-password')))
    db.commit()
    def override():
        with Session(engine) as session:
            yield session
    app.dependency_overrides[get_db] = override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def product():
    return dict(sku='SW-1', slug='sw-1', name='Test Switch', brand='Cisco', category='switches', price_uah='100.00', stock=5, specifications={'ports': '8'})
