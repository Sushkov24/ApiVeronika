"""
Rate limiter tests — mock Redis, test HTTP status codes.

Strategy:
  - Each test builds its own TestClient with a controlled Redis mock.
  - `zcard` return value determines how many requests Redis "sees" in the window.
  - Authenticated endpoint: GET /books/  (limit 10/min)
  - Anonymous endpoint:     GET /         (limit 2/min)
"""
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from cache.redis_client import get_redis_client
from database.db import Base, get_db
from main import create_app


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_client(zcard_return: int) -> TestClient:
    """Create a TestClient whose Redis mock returns *zcard_return* for zcard()."""
    engine = create_engine(
        'sqlite://',
        connect_args={'check_same_thread': False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    mock_redis = MagicMock()
    mock_redis.zcard.return_value = zcard_return
    mock_redis.zremrangebyscore.return_value = 0
    mock_redis.zadd.return_value = 1
    mock_redis.expire.return_value = True

    app = create_app()
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_redis_client] = lambda: mock_redis

    return TestClient(app)


def _get_auth_headers(client: TestClient) -> dict:
    """Register + login, return Bearer auth headers."""
    client.post('/auth/register', json={'username': 'rltestuser', 'password': 'password123'})
    r = client.post('/auth/token', json={'username': 'rltestuser', 'password': 'password123'})
    return {'Authorization': f'Bearer {r.json()["access_token"]}'}


# ---------------------------------------------------------------------------
# Authenticated users — limit: 10 req / 60 s
# ---------------------------------------------------------------------------

class TestAuthenticatedRateLimit:
    def test_under_limit_returns_200(self):
        # zcard = 5 (< 10) → request proceeds normally → GET /books/ returns 200
        client = _make_client(zcard_return=5)
        headers = _get_auth_headers(client)
        r = client.get('/books/', headers=headers)
        assert r.status_code == 200

    def test_over_limit_returns_429(self):
        # zcard = 10 (>= 10) → rate limit exceeded → 429
        client = _make_client(zcard_return=10)
        headers = _get_auth_headers(client)
        r = client.get('/books/', headers=headers)
        assert r.status_code == 429


# ---------------------------------------------------------------------------
# Anonymous users — limit: 2 req / 60 s
# ---------------------------------------------------------------------------

class TestAnonymousRateLimit:
    def test_under_limit_returns_200(self):
        # zcard = 1 (< 2) → request proceeds → GET / returns 200
        client = _make_client(zcard_return=1)
        r = client.get('/')
        assert r.status_code == 200

    def test_over_limit_returns_429(self):
        # zcard = 2 (>= 2) → rate limit exceeded → 429
        client = _make_client(zcard_return=2)
        r = client.get('/')
        assert r.status_code == 429
