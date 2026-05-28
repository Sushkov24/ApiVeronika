import uuid

import pytest
from fastapi.testclient import TestClient

from main import app
from models.books_data import books_db

client = TestClient(app)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def clear_database():
    """Reset in-memory storage before and after every test."""
    books_db.clear()
    yield
    books_db.clear()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_payload(
    title: str = "Test Book",
    author: str = "Test Author",
    description: str = "Some description",
    status: str = "available",
    year: int = 2020,
) -> dict:
    return {
        "title": title,
        "author": author,
        "description": description,
        "status": status,
        "year": year,
    }


# ===========================================================================
# GET /books/
# ===========================================================================

class TestGetAllBooks:
    def test_returns_empty_list_when_no_books(self):
        response = client.get("/books/")
        assert response.status_code == 200
        assert response.json() == []

    def test_returns_all_books(self):
        client.post("/books/", json=make_payload())
        client.post("/books/", json=make_payload(title="Another Book"))
        response = client.get("/books/")
        assert response.status_code == 200
        assert len(response.json()) == 2

    # --- filtering ---

    def test_filter_by_status_available(self):
        client.post("/books/", json=make_payload(status="available"))
        client.post("/books/", json=make_payload(title="Issued", status="issued"))
        response = client.get("/books/?status=available")
        assert response.status_code == 200
        books = response.json()
        assert len(books) == 1
        assert all(b["status"] == "available" for b in books)

    def test_filter_by_status_issued(self):
        client.post("/books/", json=make_payload(status="available"))
        client.post("/books/", json=make_payload(title="Issued", status="issued"))
        response = client.get("/books/?status=issued")
        assert response.status_code == 200
        books = response.json()
        assert len(books) == 1
        assert all(b["status"] == "issued" for b in books)

    def test_filter_by_author_case_insensitive(self):
        client.post("/books/", json=make_payload(author="Author A"))
        client.post("/books/", json=make_payload(title="Book 2", author="Author B"))
        response = client.get("/books/?author=author a")
        assert response.status_code == 200
        books = response.json()
        assert len(books) == 1
        assert books[0]["author"] == "Author A"

    def test_filter_returns_empty_when_no_match(self):
        client.post("/books/", json=make_payload(author="John"))
        response = client.get("/books/?author=Nobody")
        assert response.status_code == 200
        assert response.json() == []

    # --- sorting ---

    def test_sort_by_title_ascending(self):
        for t in ["Zebra", "Apple", "Mango"]:
            client.post("/books/", json=make_payload(title=t))
        response = client.get("/books/?sort_by=title")
        assert response.status_code == 200
        titles = [b["title"] for b in response.json()]
        assert titles == sorted(titles, key=str.lower)

    def test_sort_by_year_ascending(self):
        for i, year in enumerate([2010, 1990, 2005]):
            client.post("/books/", json=make_payload(title=f"Book{i}", year=year))
        response = client.get("/books/?sort_by=year")
        assert response.status_code == 200
        years = [b["year"] for b in response.json()]
        assert years == sorted(years)

    def test_invalid_sort_by_returns_422(self):
        response = client.get("/books/?sort_by=invalid_field")
        assert response.status_code == 422

    def test_filter_and_sort_combined(self):
        client.post("/books/", json=make_payload(title="Zebra", author="A", status="available"))
        client.post("/books/", json=make_payload(title="Apple", author="A", status="available"))
        client.post("/books/", json=make_payload(title="Mango", author="B", status="issued"))
        response = client.get("/books/?author=A&sort_by=title")
        assert response.status_code == 200
        books = response.json()
        assert len(books) == 2
        titles = [b["title"] for b in books]
        assert titles == sorted(titles, key=str.lower)


# ===========================================================================
# GET /books/{book_id}
# ===========================================================================

class TestGetBookById:
    def test_returns_book_when_found(self):
        created = client.post("/books/", json=make_payload()).json()
        response = client.get(f"/books/{created['id']}")
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

    def test_returns_correct_fields(self):
        payload = make_payload()
        created = client.post("/books/", json=payload).json()
        book = client.get(f"/books/{created['id']}").json()
        assert book["title"] == payload["title"]
        assert book["author"] == payload["author"]
        assert book["year"] == payload["year"]
        assert book["status"] == payload["status"]

    def test_returns_404_when_not_found(self):
        response = client.get(f"/books/{uuid.uuid4()}")
        assert response.status_code == 404

    def test_returns_422_for_invalid_uuid(self):
        response = client.get("/books/not-a-uuid")
        assert response.status_code == 422

    def test_filter_by_status_match(self):
        created = client.post("/books/", json=make_payload(status="available")).json()
        response = client.get(f"/books/{created['id']}?status=available")
        assert response.status_code == 200

    def test_filter_by_status_no_match_returns_404(self):
        created = client.post("/books/", json=make_payload(status="available")).json()
        response = client.get(f"/books/{created['id']}?status=issued")
        assert response.status_code == 404

    def test_filter_by_author_match(self):
        created = client.post("/books/", json=make_payload(author="Shevchenko")).json()
        response = client.get(f"/books/{created['id']}?author=shevchenko")
        assert response.status_code == 200

    def test_filter_by_author_no_match_returns_404(self):
        created = client.post("/books/", json=make_payload(author="Shevchenko")).json()
        response = client.get(f"/books/{created['id']}?author=Franko")
        assert response.status_code == 404


# ===========================================================================
# POST /books/
# ===========================================================================

class TestCreateBook:
    def test_creates_book_and_returns_201(self):
        response = client.post("/books/", json=make_payload())
        assert response.status_code == 201

    def test_response_contains_all_fields(self):
        payload = make_payload()
        book = client.post("/books/", json=payload).json()
        assert "id" in book
        assert book["title"] == payload["title"]
        assert book["author"] == payload["author"]
        assert book["description"] == payload["description"]
        assert book["status"] == payload["status"]
        assert book["year"] == payload["year"]

    def test_id_is_valid_uuid(self):
        book = client.post("/books/", json=make_payload()).json()
        uuid.UUID(book["id"])  # raises ValueError if not valid UUID

    def test_each_book_gets_unique_id(self):
        ids = {client.post("/books/", json=make_payload()).json()["id"] for _ in range(3)}
        assert len(ids) == 3

    def test_default_status_is_available(self):
        payload = {"title": "No Status Book", "author": "Author", "year": 2021}
        book = client.post("/books/", json=payload).json()
        assert book["status"] == "available"

    def test_description_is_optional(self):
        payload = {"title": "T", "author": "A", "year": 2020}
        response = client.post("/books/", json=payload)
        assert response.status_code == 201
        assert response.json()["description"] is None

    # --- validation ---

    def test_missing_title_returns_422(self):
        response = client.post("/books/", json={"author": "A", "year": 2020})
        assert response.status_code == 422

    def test_missing_author_returns_422(self):
        response = client.post("/books/", json={"title": "T", "year": 2020})
        assert response.status_code == 422

    def test_missing_year_returns_422(self):
        response = client.post("/books/", json={"title": "T", "author": "A"})
        assert response.status_code == 422

    def test_empty_title_returns_422(self):
        response = client.post("/books/", json=make_payload(title=""))
        assert response.status_code == 422

    def test_empty_author_returns_422(self):
        response = client.post("/books/", json=make_payload(author=""))
        assert response.status_code == 422

    def test_invalid_status_returns_422(self):
        response = client.post("/books/", json=make_payload(status="wrong"))
        assert response.status_code == 422

    def test_year_too_low_returns_422(self):
        response = client.post("/books/", json=make_payload(year=999))
        assert response.status_code == 422

    def test_year_too_high_returns_422(self):
        response = client.post("/books/", json=make_payload(year=2101))
        assert response.status_code == 422


# ===========================================================================
# DELETE /books/{book_id}
# ===========================================================================

class TestDeleteBook:
    def test_delete_existing_book_returns_204(self):
        created = client.post("/books/", json=make_payload()).json()
        response = client.delete(f"/books/{created['id']}")
        assert response.status_code == 204

    def test_deleted_book_no_longer_accessible(self):
        created = client.post("/books/", json=make_payload()).json()
        client.delete(f"/books/{created['id']}")
        assert client.get(f"/books/{created['id']}").status_code == 404

    def test_delete_is_idempotent_returns_204_always(self):
        non_existent = str(uuid.uuid4())
        assert client.delete(f"/books/{non_existent}").status_code == 204
        assert client.delete(f"/books/{non_existent}").status_code == 204

    def test_delete_existing_twice_is_idempotent(self):
        created = client.post("/books/", json=make_payload()).json()
        assert client.delete(f"/books/{created['id']}").status_code == 204
        assert client.delete(f"/books/{created['id']}").status_code == 204

    def test_delete_invalid_uuid_returns_422(self):
        response = client.delete("/books/not-a-uuid")
        assert response.status_code == 422

    def test_delete_does_not_affect_other_books(self):
        b1 = client.post("/books/", json=make_payload(title="Book 1")).json()
        b2 = client.post("/books/", json=make_payload(title="Book 2")).json()
        client.delete(f"/books/{b1['id']}")
        assert client.get(f"/books/{b2['id']}").status_code == 200
