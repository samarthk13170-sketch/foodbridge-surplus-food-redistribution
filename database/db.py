"""Database engine and session helpers for FoodBridge.

The engine is created once per process. Each unit of work gets its own short
session through get_session().
"""

from __future__ import annotations

from contextlib import contextmanager
from functools import lru_cache
from typing import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from utils.config import get_database_url


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Create and cache the SQLAlchemy engine for the cloud database."""
    return create_engine(
        get_database_url(),
        # Check a pooled connection before using it. This handles Neon
        # scale-to-zero suspensions, Supabase pooler timeouts and dropped
        # network connections.
        pool_pre_ping=True,
        # Recycle connections older than 5 minutes.
        pool_recycle=300,
        # Increase pool size for Streamlit's frequent reruns.
        pool_size=10,
        max_overflow=10,
        # Wait up to 30 seconds for a connection from the pool.
        pool_timeout=30,
        connect_args={
            "connect_timeout": 10,
            "application_name": "foodbridge",
            # Neon's pooled endpoint and Supabase's transaction pooler
            # (port 6543) use PgBouncer in transaction mode. Disable psycopg 3
            # automatic prepared statements for safety.
            "prepare_threshold": None,
        },
    )


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    """Create and cache the session factory."""
    return sessionmaker(
        bind=get_engine(),
        autoflush=False,
        expire_on_commit=False,
    )


@contextmanager
def get_session() -> Iterator[Session]:
    """Yield a database session.

    Commit on success. Roll back on any exception. Always close the session.
    Callers can call session.commit() or session.rollback() earlier when they
    need finer control (for example, inside the allocation transaction).
    """
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def check_connection() -> dict[str, str]:
    """Run a simple query to verify the cloud database connection."""
    with get_engine().connect() as connection:
        row = (
            connection.execute(
                text(
                    "SELECT current_database() AS database, "
                    "current_user AS db_user, "
                    "version() AS version, "
                    "NOW() AS server_time"
                )
            )
            .mappings()
            .one()
        )
    return {key: str(value) for key, value in row.items()}
