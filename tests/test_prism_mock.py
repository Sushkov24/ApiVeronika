"""
Tests for the Prism HTTP mock server (Lab 8).

Prism reads openapi.yaml and returns example responses without a real backend —
no database, no Redis, no JWT validation.

To run:
    docker-compose up prism          # start the mock server (port 4010)
    pytest tests/test_prism_mock.py -v

If Prism is not running the entire module is skipped automatically.
"""

import httpx
import pytest

PRISM_URL = "http://localhost:4010"

# Prism validates that the Authorization header is *present* for secured
# endpoints, but does NOT verify the actual token value.
AUTH = {"Authorization": "Bearer mock-token"}

# ---------------------------------------------------------------------------
# Module-level guard: skip everything if Prism is not reachable
# ---------------------------------------------------------------------------
try:
    httpx.get(f"{PRISM_URL}/", timeout=2)
except Exception:
    pytest.skip(
        "Prism not running — start with: docker-compose up prism",
        allow_module_level=True,
    )


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

class TestPrismHealth:
    def test_health_returns_200(self):
        r = httpx.get(f"{PRISM_URL}/")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"


# ---------------------------------------------------------------------------
# Auth endpoints (public — no token required)
# ---------------------------------------------------------------------------

class TestPrismAuth:
    def test_register_returns_201(self):
        r = httpx.post(
            f"{PRISM_URL}/auth/register",
            json={"username": "newuser", "password": "password123"},
        )
        assert r.status_code == 201
        assert "username" in r.json()

    def test_login_returns_200_with_tokens(self):
        r = httpx.post(
            f"{PRISM_URL}/auth/token",
            json={"username": "newuser", "password": "password123"},
        )
        assert r.status_code == 200
        data = r.json()
        assert "access_token" in data
        assert "refresh_token" in data

    def test_refresh_returns_200_with_tokens(self):
        r = httpx.post(
            f"{PRISM_URL}/auth/token/refresh",
            json={"refresh_token": "eyJhbGciOiJIUzI1NiJ9.refresh.mock"},
        )
        assert r.status_code == 200
        assert "access_token" in r.json()


# ---------------------------------------------------------------------------
# Books endpoints (JWT-protected)
# ---------------------------------------------------------------------------

class TestPrismBooks:
    def test_list_books_without_auth_returns_401(self):
        r = httpx.get(f"{PRISM_URL}/books/")
        assert r.status_code == 401

    def test_list_books_with_auth_returns_200(self):
        r = httpx.get(f"{PRISM_URL}/books/", headers=AUTH)
        assert r.status_code == 200
        data = r.json()
        assert "items" in data
        assert "total" in data

    def test_create_book_with_auth_returns_201(self):
        r = httpx.post(
            f"{PRISM_URL}/books/",
            headers=AUTH,
            json={"title": "Test Book", "author": "Test Author", "year": 2024},
        )
        assert r.status_code == 201
        data = r.json()
        assert "id" in data
        assert "title" in data

    def test_get_book_by_id_with_auth_returns_200(self):
        r = httpx.get(
            f"{PRISM_URL}/books/550e8400-e29b-41d4-a716-446655440000",
            headers=AUTH,
        )
        assert r.status_code == 200
        assert "id" in r.json()

    def test_get_book_without_auth_returns_401(self):
        r = httpx.get(f"{PRISM_URL}/books/550e8400-e29b-41d4-a716-446655440000")
        assert r.status_code == 401

    def test_delete_book_with_auth_returns_204(self):
        r = httpx.delete(
            f"{PRISM_URL}/books/550e8400-e29b-41d4-a716-446655440000",
            headers=AUTH,
        )
        assert r.status_code == 204
