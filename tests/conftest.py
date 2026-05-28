from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from cache.redis_client import get_redis_client
from database.db import Base, get_db
from main import create_app


@pytest.fixture
def client():
    engine = create_engine(
        'sqlite://',
        connect_args={'check_same_thread': False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    # No-op Redis mock: zcard always 0 → rate limiter never triggers in regular tests
    mock_redis = MagicMock()
    mock_redis.zcard.return_value = 0
    mock_redis.zremrangebyscore.return_value = 0
    mock_redis.zadd.return_value = 1
    mock_redis.expire.return_value = True

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_redis_client] = lambda: mock_redis

    with TestClient(app) as c:
        yield c

    Base.metadata.drop_all(engine)


@pytest.fixture
def auth_headers(client):
    client.post('/auth/register', json={'username': 'testuser', 'password': 'password123'})
    r = client.post('/auth/token', json={'username': 'testuser', 'password': 'password123'})
    token = r.json()['access_token']
    return {'Authorization': f'Bearer {token}'}
