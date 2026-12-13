"""Pytest configuration and fixtures."""
import pytest
import asyncio
from unittest.mock import AsyncMock
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def test_db():
    """Create a test database."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    # Create tables from schema.sql
    schema_path = __import__("pathlib").Path(__file__).parent.parent / "scripts" / "schema.sql"
    with open(schema_path) as f:
        schema = f.read()

    async with engine.begin() as conn:
        for statement in schema.split(";"):
            statement = statement.strip()
            if statement:
                await conn.execute(text(statement))

    yield async_session

    await engine.dispose()


# Mock repository fixture
@pytest.fixture
def mock_repo():
    from app.infrastructure.repositories.sqlite_repo import SQLiteRepository
    return AsyncMock(spec=SQLiteRepository)