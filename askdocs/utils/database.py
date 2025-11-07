"""Database utilities for AskDocs."""

from __future__ import annotations

from typing import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from .settings import get_settings


_engine: AsyncEngine | None = None
_session_factory: sessionmaker | None = None


def get_engine() -> AsyncEngine:
    """Create (or reuse) the global async SQLAlchemy engine."""

    global _engine

    if _engine is None:
        settings = get_settings()
        _engine = create_async_engine(settings.database_url, future=True, echo=False)

    return _engine


def get_session_factory() -> sessionmaker:
    """Return the lazily initialized session factory."""

    global _session_factory

    if _session_factory is None:
        _session_factory = sessionmaker(
            get_engine(), expire_on_commit=False, class_=AsyncSession
        )

    return _session_factory


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency that yields an async database session."""

    session_factory = get_session_factory()
    async with session_factory() as session:  # type: ignore[call-arg]
        yield session


