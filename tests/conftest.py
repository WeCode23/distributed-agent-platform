
import pytest
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from daep_platform.config import get_settings
from daep_platform.persistence.database import get_db_session
from services.api.main import app

test_engine = create_async_engine(
    get_settings().database_url,
    poolclass=NullPool,
)

TestSessionFactory = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def override_get_db_session():
    async with TestSessionFactory() as session:
        yield session


@pytest.fixture(autouse=True)
def override_database_dependency():
    app.dependency_overrides[get_db_session] = override_get_db_session
    yield
    app.dependency_overrides.pop(get_db_session, None)


@pytest.fixture
def test_session_factory():
    return TestSessionFactory