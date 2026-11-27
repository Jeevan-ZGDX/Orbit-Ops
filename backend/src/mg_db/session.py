"""Database engine and session management for sync and async execution."""

from collections.abc import AsyncGenerator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from mg_core.config import get_settings
from mg_db.models import Base

settings = get_settings()

db_url = settings.DATABASE_URL

# Ensure SQLite directory exists if file-based
if "sqlite" in db_url:
    raw_file = db_url.split("///")[-1]
    if raw_file and not raw_file.startswith(":memory:"):
        Path(raw_file).parent.mkdir(parents=True, exist_ok=True)

# Async URL conversion
if db_url.startswith("sqlite:///"):
    async_db_url = db_url.replace("sqlite:///", "sqlite+aiosqlite:///")
    sync_db_url = db_url
elif db_url.startswith("sqlite+aiosqlite:///"):
    async_db_url = db_url
    sync_db_url = db_url.replace("sqlite+aiosqlite:///", "sqlite:///")
elif db_url.startswith("postgresql+psycopg://"):
    async_db_url = db_url
    sync_db_url = db_url
elif db_url.startswith("postgresql://"):
    async_db_url = db_url.replace("postgresql://", "postgresql+psycopg://")
    sync_db_url = db_url
else:
    async_db_url = db_url
    sync_db_url = db_url

async_engine = create_async_engine(
    async_db_url,
    echo=False,
    future=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

sync_engine = create_engine(sync_db_url, echo=False)
SyncSessionLocal = sessionmaker(bind=sync_engine, class_=Session, expire_on_commit=False)


async def init_db() -> None:
    """Create all database tables."""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


def init_db_sync() -> None:
    """Synchronously create all database tables."""
    Base.metadata.create_all(bind=sync_engine)


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for FastAPI route handlers."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
