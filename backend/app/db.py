"""Database engine and session management."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings


class Database:
    """Owns the SQLAlchemy engine and session factory for one application."""

    def __init__(self, settings: Settings) -> None:
        self.engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_size=settings.database_pool_size,
            max_overflow=settings.database_max_overflow,
        )
        self.session_factory = sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False, class_=Session
        )

    @contextmanager
    def session(self) -> Iterator[Session]:
        session = self.session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def wait_until_ready(self, retries: int) -> None:
        """Block until PostgreSQL accepts a trivial query (used at startup)."""
        last_error: Exception | None = None
        for _ in range(max(1, retries)):
            try:
                with self.engine.connect() as connection:
                    connection.execute(text("SELECT 1"))
                return
            except Exception as exc:  # pragma: no cover - depends on infrastructure
                last_error = exc
                import time

                time.sleep(1)
        raise RuntimeError(f"Database is not reachable: {last_error}") from last_error

    def dispose(self) -> None:
        self.engine.dispose()
