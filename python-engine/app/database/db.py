from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.core.config import settings


def _make_engine():
    return create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
        future=True,
    )

engine = _make_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def rebind_engine():
    global engine
    try:
        engine.dispose()
    except Exception:
        pass
    engine = _make_engine()
    SessionLocal.configure(bind=engine)
    return engine


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
