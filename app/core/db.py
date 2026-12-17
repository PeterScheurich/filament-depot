"""Database setup (SQLAlchemy on SQLite, E-28/E-35)."""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.database_url,
    # SQLite + a threaded web server needs this; FastAPI may use a
    # different thread per request than the one that created the engine.
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Base class every ORM model inherits from."""


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one database session per request."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
