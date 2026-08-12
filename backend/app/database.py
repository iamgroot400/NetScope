"""SQLAlchemy engine, session factory and declarative base.

The engine is created from ``settings.database_url``; SQLite gets the extra
pragmas it needs to behave under concurrent access, while any other backend
(PostgreSQL) is configured with a normal pool. Nothing else in the codebase
knows which database is in use.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import DateTime, Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.types import TypeDecorator

from app.config import settings


class UTCDateTime(TypeDecorator):
    """A datetime column that is always timezone-aware UTC in Python.

    SQLite has no native timestamp type and hands back naive datetimes even for
    ``DateTime(timezone=True)`` columns. Without normalisation that produces two
    real defects: arithmetic between a stored timestamp and ``datetime.now(utc)``
    raises TypeError, and the API serialises timestamps with no offset, which a
    browser then renders in local time. Normalising on the way in and out fixes
    both, and keeps behaviour identical on PostgreSQL.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            value = value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

    def process_result_value(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class Base(DeclarativeBase):
    """Declarative base for every NetScope ORM model."""


def _build_engine() -> Engine:
    connect_args: dict[str, Any] = {}
    kwargs: dict[str, Any] = {"pool_pre_ping": True, "future": True}

    if settings.is_sqlite:
        # Scans are written from a worker task while HTTP handlers read, so the
        # connection must be usable from more than the creating thread.
        connect_args["check_same_thread"] = False
        db_path = settings.database_url.replace("sqlite:///", "")
        if db_path and db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    return create_engine(settings.database_url, connect_args=connect_args, **kwargs)


engine = _build_engine()
SessionLocal = sessionmaker(
    bind=engine, autocommit=False, autoflush=False, expire_on_commit=False
)


@event.listens_for(Engine, "connect")
def _set_sqlite_pragmas(dbapi_connection: Any, _connection_record: Any) -> None:
    """Enable FK enforcement and WAL for SQLite connections.

    SQLite ignores ``ON DELETE CASCADE`` unless foreign_keys is switched on per
    connection, which the scan → host → port cascade depends on.
    """
    if not settings.is_sqlite:
        return
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
    finally:
        cursor.close()


def get_db() -> Iterator[Session]:
    """FastAPI dependency yielding a request-scoped session."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@contextmanager
def session_scope() -> Iterator[Session]:
    """Transactional session for code outside the request cycle (scan worker)."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
