"""Database connection and session management."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    AsyncEngine,
    create_async_engine,
    async_sessionmaker,
)

from app.config import config

logger = logging.getLogger(__name__)

# Global engine and session maker
_engine: AsyncEngine | None = None
_async_session_maker: async_sessionmaker[AsyncSession] | None = None


# Import Base from models (done here to avoid circular imports)
def get_base():
    from app.database.models import Base
    return Base


def get_engine() -> AsyncEngine:
    """Get or create the database engine.

    Returns:
        AsyncEngine: SQLAlchemy async engine
    """
    global _engine, _async_session_maker

    if _engine is None:
        database_url = (
            f"postgresql+asyncpg://"
            f"{config.POSTGRES_USER}:{config.POSTGRES_PASSWORD}"
            f"@{config.POSTGRES_HOST}:{config.POSTGRES_PORT}/{config.POSTGRES_DB}"
        )

        logger.info(f"🔗 Creating database engine for {config.POSTGRES_HOST}:{config.POSTGRES_PORT}/{config.POSTGRES_DB}")

        _engine = create_async_engine(
            database_url,
            echo=config.DEBUG_SQL,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
        )

        _async_session_maker = async_sessionmaker(
            _engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    return _engine


@property
def engine() -> AsyncEngine:
    """Get the database engine property."""
    return get_engine()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Get a database session.

    Yields:
        AsyncSession: Database session

    Example:
        async for session in get_db_session():
            result = await session.execute(query)
    """
    async_session_maker = async_sessionmaker(
        get_engine(),
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_db_context() -> AsyncGenerator[AsyncSession, None]:
    """Get a database session as a context manager.

    Yields:
        AsyncSession: Database session

    Example:
        async with get_db_context() as session:
            result = await session.execute(query)
    """
    async_session_maker = async_sessionmaker(
        get_engine(),
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    """Initialize the database.

    This should be called on application startup to ensure
    database tables exist.
    """
    try:
        async with get_engine().begin() as conn:
            # Import models here to ensure they're registered with Base
            from app.database import models  # noqa: F401

            Base = get_base()
            await conn.run_sync(Base.metadata.create_all)
            logger.info("✅ Database tables initialized")
    except Exception as e:
        logger.error(f"❌ Failed to initialize database: {e}")
        raise


async def close_db() -> None:
    """Close the database connection.

    This should be called on application shutdown.
    """
    global _engine, _async_session_maker

    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _async_session_maker = None
        logger.info("✅ Database connection closed")
