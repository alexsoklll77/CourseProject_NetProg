from sqlalchemy import text
from app.database import get_engine, get_db


def test_database_session(tmp_path, monkeypatch):
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{tmp_path / "connection.db"}')
    get_engine.cache_clear()
    engine = get_engine()
    try:
        assert get_engine() is engine
        sessions = get_db()
        db = next(sessions)
        assert db.execute(text('SELECT 1')).scalar() == 1
        sessions.close()
    finally:
        engine.dispose()
        get_engine.cache_clear()
