import os

# Must be set BEFORE any app-level imports
os.environ["TESTING"] = "1"

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from mongomock_motor import AsyncMongoMockClient


@pytest_asyncio.fixture
async def mock_collection():
    """Fresh in-memory MongoDB collection per test."""
    mock_client = AsyncMongoMockClient()
    collection = mock_client["test"]["books"]
    yield collection


@pytest_asyncio.fixture
async def client(mock_collection):
    from database.db import get_collection
    from main import app

    async def override_get_collection():
        return mock_collection

    app.dependency_overrides[get_collection] = override_get_collection
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac
    app.dependency_overrides.clear()

