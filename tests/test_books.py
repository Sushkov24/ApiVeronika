import uuid

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_payload(
    title='Test Book',
    author='Test Author',
    description='Some description',
    status='available',
    year=2020,
):
    return {
        'title': title,
        'author': author,
        'description': description,
        'status': status,
        'year': year,
    }


# ===========================================================================
# GET /books/   — limit-offset pagination
# ===========================================================================

class TestGetAllBooks:
    def test_returns_empty_list(self, client):
        r = client.get('/books/')
        assert r.status_code == 200
        data = r.get_json()
        assert data['items'] == []
        assert data['total'] == 0
        assert data['limit'] == 10
        assert data['offset'] == 0

    def test_returns_all_books(self, client):
        client.post('/books/', json=make_payload())
        client.post('/books/', json=make_payload(title='Book 2'))
        data = client.get('/books/').get_json()
        assert data['total'] == 2
        assert len(data['items']) == 2

    def test_returns_correct_fields(self, client):
        client.post('/books/', json=make_payload())
        book = client.get('/books/').get_json()['items'][0]
        for field in ('id', 'title', 'author', 'description', 'status', 'year'):
            assert field in book

    def test_default_limit(self, client):
        for i in range(15):
            client.post('/books/', json=make_payload(title=f'Book {i:02d}'))
        data = client.get('/books/').get_json()
        assert len(data['items']) == 10
        assert data['total'] == 15

    def test_custom_limit(self, client):
        for i in range(5):
            client.post('/books/', json=make_payload(title=f'Book {i}'))
        data = client.get('/books/?limit=2').get_json()
        assert len(data['items']) == 2
        assert data['limit'] == 2

    def test_offset(self, client):
        for i in range(3):
            client.post('/books/', json=make_payload(title=f'Book {i}'))
        data = client.get('/books/?offset=1').get_json()
        assert len(data['items']) == 2
        assert data['total'] == 3
        assert data['offset'] == 1

    def test_limit_offset_combined(self, client):
        for i in range(5):
            client.post('/books/', json=make_payload(title=f'Book {i}'))
        data = client.get('/books/?limit=2&offset=2').get_json()
        assert len(data['items']) == 2
        assert data['total'] == 5

    def test_total_ignores_limit(self, client):
        for i in range(5):
            client.post('/books/', json=make_payload(title=f'Book {i}'))
        data = client.get('/books/?limit=2').get_json()
        assert data['total'] == 5

    def test_filter_by_status_available(self, client):
        client.post('/books/', json=make_payload(status='available'))
        client.post('/books/', json=make_payload(status='issued'))
        data = client.get('/books/?status=available').get_json()
        assert data['total'] == 1
        assert data['items'][0]['status'] == 'available'

    def test_filter_by_status_issued(self, client):
        client.post('/books/', json=make_payload(status='available'))
        client.post('/books/', json=make_payload(status='issued'))
        data = client.get('/books/?status=issued').get_json()
        assert data['total'] == 1
        assert data['items'][0]['status'] == 'issued'

    def test_filter_by_author(self, client):
        client.post('/books/', json=make_payload(author='Shevchenko'))
        client.post('/books/', json=make_payload(author='Franko'))
        data = client.get('/books/?author=Shevchenko').get_json()
        assert data['total'] == 1
        assert data['items'][0]['author'] == 'Shevchenko'

    def test_filter_by_author_case_insensitive(self, client):
        client.post('/books/', json=make_payload(author='Shevchenko'))
        data = client.get('/books/?author=shevchenko').get_json()
        assert data['total'] == 1

    def test_sort_by_title(self, client):
        for title in ('Zebra', 'Apple', 'Mango'):
            client.post('/books/', json=make_payload(title=title))
        titles = [b['title'] for b in client.get('/books/?sort_by=title').get_json()['items']]
        assert titles == sorted(titles)

    def test_sort_by_year(self, client):
        for year in (2000, 1990, 2010):
            client.post('/books/', json=make_payload(year=year))
        years = [b['year'] for b in client.get('/books/?sort_by=year').get_json()['items']]
        assert years == sorted(years)

    def test_invalid_limit_zero_returns_422(self, client):
        assert client.get('/books/?limit=0').status_code == 422

    def test_invalid_limit_over_100_returns_422(self, client):
        assert client.get('/books/?limit=101').status_code == 422

    def test_invalid_offset_negative_returns_422(self, client):
        assert client.get('/books/?offset=-1').status_code == 422

    def test_invalid_status_returns_422(self, client):
        assert client.get('/books/?status=unknown').status_code == 422

    def test_invalid_sort_by_returns_422(self, client):
        assert client.get('/books/?sort_by=invalid').status_code == 422


# ===========================================================================
# GET /books/<id>
# ===========================================================================

class TestGetBookById:
    def test_returns_book(self, client):
        created = client.post('/books/', json=make_payload()).get_json()
        r = client.get(f'/books/{created["id"]}')
        assert r.status_code == 200

    def test_returns_correct_fields(self, client):
        created = client.post(
            '/books/', json=make_payload(title='My Book', author='My Author', year=2021)
        ).get_json()
        book = client.get(f'/books/{created["id"]}').get_json()
        assert book['title'] == 'My Book'
        assert book['author'] == 'My Author'
        assert book['year'] == 2021
        assert book['status'] == 'available'

    def test_not_found_returns_404(self, client):
        r = client.get(f'/books/{uuid.uuid4()}')
        assert r.status_code == 404

    def test_invalid_uuid_returns_422(self, client):
        r = client.get('/books/not-a-uuid')
        assert r.status_code == 422

    def test_filter_by_status_match(self, client):
        created = client.post('/books/', json=make_payload(status='available')).get_json()
        assert client.get(f'/books/{created["id"]}?status=available').status_code == 200

    def test_filter_by_status_no_match_returns_404(self, client):
        created = client.post('/books/', json=make_payload(status='available')).get_json()
        assert client.get(f'/books/{created["id"]}?status=issued').status_code == 404

    def test_filter_by_author_match(self, client):
        created = client.post('/books/', json=make_payload(author='Shevchenko')).get_json()
        assert client.get(f'/books/{created["id"]}?author=shevchenko').status_code == 200

    def test_filter_by_author_no_match_returns_404(self, client):
        created = client.post('/books/', json=make_payload(author='Shevchenko')).get_json()
        assert client.get(f'/books/{created["id"]}?author=Franko').status_code == 404


# ===========================================================================
# POST /books/
# ===========================================================================

class TestCreateBook:
    def test_create_returns_201(self, client):
        r = client.post('/books/', json=make_payload())
        assert r.status_code == 201

    def test_response_contains_all_fields(self, client):
        book = client.post('/books/', json=make_payload()).get_json()
        for field in ('id', 'title', 'author', 'description', 'status', 'year'):
            assert field in book

    def test_id_is_valid_uuid(self, client):
        book = client.post('/books/', json=make_payload()).get_json()
        uuid.UUID(book['id'])  # raises if invalid

    def test_default_status_is_available(self, client):
        payload = make_payload()
        del payload['status']
        book = client.post('/books/', json=payload).get_json()
        assert book['status'] == 'available'

    def test_status_issued(self, client):
        book = client.post('/books/', json=make_payload(status='issued')).get_json()
        assert book['status'] == 'issued'

    def test_description_optional(self, client):
        payload = make_payload()
        del payload['description']
        book = client.post('/books/', json=payload).get_json()
        assert book['description'] is None

    def test_missing_title_returns_422(self, client):
        payload = make_payload()
        del payload['title']
        assert client.post('/books/', json=payload).status_code == 422

    def test_missing_author_returns_422(self, client):
        payload = make_payload()
        del payload['author']
        assert client.post('/books/', json=payload).status_code == 422

    def test_missing_year_returns_422(self, client):
        payload = make_payload()
        del payload['year']
        assert client.post('/books/', json=payload).status_code == 422

    def test_empty_body_returns_422(self, client):
        assert client.post('/books/', json={}).status_code == 422

    def test_invalid_status_returns_422(self, client):
        assert client.post('/books/', json=make_payload(status='unknown')).status_code == 422

    def test_year_too_small_returns_422(self, client):
        assert client.post('/books/', json=make_payload(year=999)).status_code == 422

    def test_year_too_large_returns_422(self, client):
        assert client.post('/books/', json=make_payload(year=2101)).status_code == 422

    def test_each_book_gets_unique_id(self, client):
        id1 = client.post('/books/', json=make_payload()).get_json()['id']
        id2 = client.post('/books/', json=make_payload()).get_json()['id']
        assert id1 != id2


# ===========================================================================
# DELETE /books/<id>
# ===========================================================================

class TestDeleteBook:
    def test_delete_existing_returns_204(self, client):
        created = client.post('/books/', json=make_payload()).get_json()
        assert client.delete(f'/books/{created["id"]}').status_code == 204

    def test_deleted_book_not_accessible(self, client):
        created = client.post('/books/', json=make_payload()).get_json()
        client.delete(f'/books/{created["id"]}')
        assert client.get(f'/books/{created["id"]}').status_code == 404

    def test_delete_nonexistent_returns_204(self, client):
        assert client.delete(f'/books/{uuid.uuid4()}').status_code == 204

    def test_delete_invalid_uuid_returns_422(self, client):
        assert client.delete('/books/not-a-uuid').status_code == 422

    def test_delete_twice_is_idempotent(self, client):
        created = client.post('/books/', json=make_payload()).get_json()
        client.delete(f'/books/{created["id"]}')
        assert client.delete(f'/books/{created["id"]}').status_code == 204

    def test_delete_does_not_affect_other_books(self, client):
        b1 = client.post('/books/', json=make_payload(title='B1')).get_json()
        b2 = client.post('/books/', json=make_payload(title='B2')).get_json()
        client.delete(f'/books/{b1["id"]}')
        assert client.get(f'/books/{b2["id"]}').status_code == 200
