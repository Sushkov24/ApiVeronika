import uuid

import pytest
from httpx import AsyncClient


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
# GET /books/   — cursor pagination
# ===========================================================================

class TestGetAllBooks:
    async def test_returns_empty_list(self, client: AsyncClient):
        r = await client.get("/books/")
        assert r.status_code == 200
        data = r.json()
        assert data["items"] == []
        assert data["next_cursor"] is None

    async def test_returns_all_books(self, client: AsyncClient):
        await client.post("/books/", json=make_payload())
        await client.post("/books/", json=make_payload(title="B2"))
        r = await client.get("/books/")
        assert r.status_code == 200
        assert len(r.json()["items"]) == 2

    async def test_limit_in_response(self, client: AsyncClient):
        r = await client.get("/books/?limit=5")
        assert r.json()["limit"] == 5

    async def test_no_next_cursor_when_fewer_items_than_limit(self, client: AsyncClient):
        for i in range(3):
            await client.post("/books/", json=make_payload(title=f"Book{i}"))
        r = await client.get("/books/?limit=10")
        data = r.json()
        assert len(data["items"]) == 3
        assert data["next_cursor"] is None

    async def test_next_cursor_present_when_more_items_exist(self, client: AsyncClient):
        for i in range(5):
            await client.post("/books/", json=make_payload(title=f"Book{i}"))
        r = await client.get("/books/?limit=3")
        data = r.json()
        assert len(data["items"]) == 3
        assert data["next_cursor"] is not None

    async def test_cursor_pagination_second_page(self, client: AsyncClient):
        for i in range(5):
            await client.post("/books/", json=make_payload(title=f"Book{i}"))
        page1 = (await client.get("/books/?limit=2")).json()
        assert len(page1["items"]) == 2
        cursor = page1["next_cursor"]
        assert cursor is not None

        page2 = (await client.get(f"/books/?limit=2&cursor={cursor}")).json()
        assert len(page2["items"]) == 2
        # no overlap between pages
        ids1 = {b["id"] for b in page1["items"]}
        ids2 = {b["id"] for b in page2["items"]}
        assert ids1.isdisjoint(ids2)

    async def test_cursor_pagination_full_cycle(self, client: AsyncClient):
        for i in range(5):
            await client.post("/books/", json=make_payload(title=f"Book{i}"))

        all_ids: list = []
        cursor = None
        while True:
            url = f"/books/?limit=2" + (f"&cursor={cursor}" if cursor else "")
            data = (await client.get(url)).json()
            all_ids.extend(b["id"] for b in data["items"])
            cursor = data["next_cursor"]
            if cursor is None:
                break

        assert len(all_ids) == 5
        assert len(set(all_ids)) == 5  # no duplicates

    async def test_last_page_has_no_next_cursor(self, client: AsyncClient):
        for i in range(4):
            await client.post("/books/", json=make_payload(title=f"Book{i}"))
        page1 = (await client.get("/books/?limit=3")).json()
        assert page1["next_cursor"] is not None
        page2 = (await client.get(f"/books/?limit=3&cursor={page1['next_cursor']}")).json()
        assert page2["next_cursor"] is None
        assert len(page2["items"]) == 1

    async def test_cursor_after_last_item_returns_empty(self, client: AsyncClient):
        created = (await client.post("/books/", json=make_payload())).json()
        r = await client.get(f"/books/?limit=10&cursor={created['id']}")
        data = r.json()
        assert data["items"] == []
        assert data["next_cursor"] is None

    async def test_invalid_cursor_returns_422(self, client: AsyncClient):
        r = await client.get("/books/?cursor=not-a-uuid")
        assert r.status_code == 422

    async def test_limit_too_large_returns_422(self, client: AsyncClient):
        r = await client.get("/books/?limit=101")
        assert r.status_code == 422

    async def test_zero_limit_returns_422(self, client: AsyncClient):
        r = await client.get("/books/?limit=0")
        assert r.status_code == 422

    # --- filtering ---

    async def test_filter_by_status_available(self, client: AsyncClient):
        await client.post("/books/", json=make_payload(status="available"))
        await client.post("/books/", json=make_payload(title="Issued", status="issued"))
        r = await client.get("/books/?status=available")
        data = r.json()
        assert len(data["items"]) == 1
        assert all(b["status"] == "available" for b in data["items"])

    async def test_filter_by_status_issued(self, client: AsyncClient):
        await client.post("/books/", json=make_payload(status="available"))
        await client.post("/books/", json=make_payload(title="Issued", status="issued"))
        r = await client.get("/books/?status=issued")
        data = r.json()
        assert len(data["items"]) == 1
        assert all(b["status"] == "issued" for b in data["items"])

    async def test_filter_by_author_case_insensitive(self, client: AsyncClient):
        await client.post("/books/", json=make_payload(author="Author A"))
        await client.post("/books/", json=make_payload(title="B2", author="Author B"))
        r = await client.get("/books/?author=author a")
        data = r.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["author"] == "Author A"

    async def test_filter_returns_empty_when_no_match(self, client: AsyncClient):
        await client.post("/books/", json=make_payload(author="John"))
        r = await client.get("/books/?author=Nobody")
        assert r.json()["items"] == []

    async def test_cursor_pagination_respects_filter(self, client: AsyncClient):
        for i in range(4):
            await client.post("/books/", json=make_payload(title=f"A{i}", status="available"))
        for i in range(3):
            await client.post("/books/", json=make_payload(title=f"I{i}", status="issued"))

        all_ids: list = []
        cursor = None
        while True:
            url = f"/books/?status=available&limit=2" + (f"&cursor={cursor}" if cursor else "")
            data = (await client.get(url)).json()
            all_ids.extend(b["id"] for b in data["items"])
            assert all(b["status"] == "available" for b in data["items"])
            cursor = data["next_cursor"]
            if cursor is None:
                break
        assert len(all_ids) == 4


# ===========================================================================
# GET /books/{book_id}
# ===========================================================================

class TestGetBookById:
    async def test_returns_book(self, client: AsyncClient):
        created = (await client.post("/books/", json=make_payload())).json()
        r = await client.get(f"/books/{created['id']}")
        assert r.status_code == 200
        assert r.json()["id"] == created["id"]

    async def test_returns_correct_fields(self, client: AsyncClient):
        payload = make_payload()
        created = (await client.post("/books/", json=payload)).json()
        book = (await client.get(f"/books/{created['id']}")).json()
        assert book["title"] == payload["title"]
        assert book["author"] == payload["author"]
        assert book["year"] == payload["year"]
        assert book["status"] == payload["status"]

    async def test_not_found_returns_404(self, client: AsyncClient):
        r = await client.get(f"/books/{uuid.uuid4()}")
        assert r.status_code == 404

    async def test_invalid_uuid_returns_422(self, client: AsyncClient):
        r = await client.get("/books/not-a-uuid")
        assert r.status_code == 422

    async def test_filter_by_status_match(self, client: AsyncClient):
        created = (await client.post("/books/", json=make_payload(status="available"))).json()
        r = await client.get(f"/books/{created['id']}?status=available")
        assert r.status_code == 200

    async def test_filter_by_status_no_match_returns_404(self, client: AsyncClient):
        created = (await client.post("/books/", json=make_payload(status="available"))).json()
        r = await client.get(f"/books/{created['id']}?status=issued")
        assert r.status_code == 404

    async def test_filter_by_author_match(self, client: AsyncClient):
        created = (await client.post("/books/", json=make_payload(author="Shevchenko"))).json()
        r = await client.get(f"/books/{created['id']}?author=shevchenko")
        assert r.status_code == 200

    async def test_filter_by_author_no_match_returns_404(self, client: AsyncClient):
        created = (await client.post("/books/", json=make_payload(author="Shevchenko"))).json()
        r = await client.get(f"/books/{created['id']}?author=Franko")
        assert r.status_code == 404


# ===========================================================================
# POST /books/
# ===========================================================================

class TestCreateBook:
    async def test_creates_book_returns_201(self, client: AsyncClient):
        r = await client.post("/books/", json=make_payload())
        assert r.status_code == 201

    async def test_response_contains_all_fields(self, client: AsyncClient):
        payload = make_payload()
        book = (await client.post("/books/", json=payload)).json()
        assert "id" in book
        assert book["title"] == payload["title"]
        assert book["author"] == payload["author"]
        assert book["description"] == payload["description"]
        assert book["status"] == payload["status"]
        assert book["year"] == payload["year"]

    async def test_id_is_valid_uuid(self, client: AsyncClient):
        book = (await client.post("/books/", json=make_payload())).json()
        uuid.UUID(book["id"])  # raises ValueError if invalid

    async def test_each_book_gets_unique_id(self, client: AsyncClient):
        ids = {
            (await client.post("/books/", json=make_payload())).json()["id"]
            for _ in range(3)
        }
        assert len(ids) == 3

    async def test_default_status_is_available(self, client: AsyncClient):
        book = (
            await client.post("/books/", json={"title": "T", "author": "A", "year": 2020})
        ).json()
        assert book["status"] == "available"

    async def test_description_is_optional(self, client: AsyncClient):
        r = await client.post("/books/", json={"title": "T", "author": "A", "year": 2020})
        assert r.status_code == 201
        assert r.json()["description"] is None

    async def test_missing_title_returns_422(self, client: AsyncClient):
        r = await client.post("/books/", json={"author": "A", "year": 2020})
        assert r.status_code == 422

    async def test_missing_author_returns_422(self, client: AsyncClient):
        r = await client.post("/books/", json={"title": "T", "year": 2020})
        assert r.status_code == 422

    async def test_missing_year_returns_422(self, client: AsyncClient):
        r = await client.post("/books/", json={"title": "T", "author": "A"})
        assert r.status_code == 422

    async def test_empty_title_returns_422(self, client: AsyncClient):
        r = await client.post("/books/", json=make_payload(title=""))
        assert r.status_code == 422

    async def test_empty_author_returns_422(self, client: AsyncClient):
        r = await client.post("/books/", json=make_payload(author=""))
        assert r.status_code == 422

    async def test_invalid_status_returns_422(self, client: AsyncClient):
        r = await client.post("/books/", json=make_payload(status="wrong"))
        assert r.status_code == 422

    async def test_year_too_low_returns_422(self, client: AsyncClient):
        r = await client.post("/books/", json=make_payload(year=999))
        assert r.status_code == 422

    async def test_year_too_high_returns_422(self, client: AsyncClient):
        r = await client.post("/books/", json=make_payload(year=2101))
        assert r.status_code == 422


# ===========================================================================
# DELETE /books/{book_id}
# ===========================================================================

class TestDeleteBook:
    async def test_delete_existing_returns_204(self, client: AsyncClient):
        created = (await client.post("/books/", json=make_payload())).json()
        r = await client.delete(f"/books/{created['id']}")
        assert r.status_code == 204

    async def test_deleted_book_not_accessible(self, client: AsyncClient):
        created = (await client.post("/books/", json=make_payload())).json()
        await client.delete(f"/books/{created['id']}")
        assert (await client.get(f"/books/{created['id']}")).status_code == 404

    async def test_delete_non_existent_is_idempotent(self, client: AsyncClient):
        non_existent = str(uuid.uuid4())
        assert (await client.delete(f"/books/{non_existent}")).status_code == 204
        assert (await client.delete(f"/books/{non_existent}")).status_code == 204

    async def test_delete_existing_twice_is_idempotent(self, client: AsyncClient):
        created = (await client.post("/books/", json=make_payload())).json()
        assert (await client.delete(f"/books/{created['id']}")).status_code == 204
        assert (await client.delete(f"/books/{created['id']}")).status_code == 204

    async def test_delete_invalid_uuid_returns_422(self, client: AsyncClient):
        r = await client.delete("/books/not-a-uuid")
        assert r.status_code == 422

    async def test_delete_does_not_affect_other_books(self, client: AsyncClient):
        b1 = (await client.post("/books/", json=make_payload(title="B1"))).json()
        b2 = (await client.post("/books/", json=make_payload(title="B2"))).json()
        await client.delete(f"/books/{b1['id']}")
        assert (await client.get(f"/books/{b2['id']}")).status_code == 200

