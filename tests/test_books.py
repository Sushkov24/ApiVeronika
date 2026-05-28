import uuid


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
    def test_returns_empty_list(self, client, auth_headers):
        r = client.get('/books/', headers=auth_headers)
        assert r.status_code == 200
        data = r.json()
        assert data['items'] == []
        assert data['total'] == 0
        assert data['limit'] == 10
        assert data['offset'] == 0

    def test_returns_all_books(self, client, auth_headers):
        client.post('/books/', json=make_payload(), headers=auth_headers)
        client.post('/books/', json=make_payload(title='Book 2'), headers=auth_headers)
        data = client.get('/books/', headers=auth_headers).json()
        assert data['total'] == 2
        assert len(data['items']) == 2

    def test_returns_correct_fields(self, client, auth_headers):
        client.post('/books/', json=make_payload(), headers=auth_headers)
        book = client.get('/books/', headers=auth_headers).json()['items'][0]
        for field in ('id', 'title', 'author', 'description', 'status', 'year'):
            assert field in book

    def test_default_limit(self, client, auth_headers):
        for i in range(15):
            client.post('/books/', json=make_payload(title=f'Book {i:02d}'), headers=auth_headers)
        data = client.get('/books/', headers=auth_headers).json()
        assert len(data['items']) == 10
        assert data['total'] == 15

    def test_custom_limit(self, client, auth_headers):
        for i in range(5):
            client.post('/books/', json=make_payload(title=f'Book {i}'), headers=auth_headers)
        data = client.get('/books/?limit=3', headers=auth_headers).json()
        assert len(data['items']) == 3
        assert data['limit'] == 3

    def test_offset(self, client, auth_headers):
        for i in range(5):
            client.post('/books/', json=make_payload(title=f'Book {i}'), headers=auth_headers)
        data = client.get('/books/?offset=3', headers=auth_headers).json()
        assert len(data['items']) == 2
        assert data['offset'] == 3

    def test_limit_offset_combined(self, client, auth_headers):
        for i in range(10):
            client.post('/books/', json=make_payload(title=f'Book {i:02d}'), headers=auth_headers)
        data = client.get('/books/?limit=3&offset=4', headers=auth_headers).json()
        assert len(data['items']) == 3
        assert data['offset'] == 4

    def test_total_ignores_limit(self, client, auth_headers):
        for i in range(5):
            client.post('/books/', json=make_payload(title=f'Book {i}'), headers=auth_headers)
        data = client.get('/books/?limit=2', headers=auth_headers).json()
        assert data['total'] == 5
        assert len(data['items']) == 2

    def test_filter_by_status_available(self, client, auth_headers):
        client.post('/books/', json=make_payload(status='available'), headers=auth_headers)
        client.post('/books/', json=make_payload(title='B2', status='issued'), headers=auth_headers)
        data = client.get('/books/?status=available', headers=auth_headers).json()
        assert data['total'] == 1
        assert data['items'][0]['status'] == 'available'

    def test_filter_by_status_issued(self, client, auth_headers):
        client.post('/books/', json=make_payload(status='available'), headers=auth_headers)
        client.post('/books/', json=make_payload(title='B2', status='issued'), headers=auth_headers)
        data = client.get('/books/?status=issued', headers=auth_headers).json()
        assert data['total'] == 1
        assert data['items'][0]['status'] == 'issued'

    def test_filter_by_author(self, client, auth_headers):
        client.post('/books/', json=make_payload(author='Alice'), headers=auth_headers)
        client.post('/books/', json=make_payload(title='B2', author='Bob'), headers=auth_headers)
        data = client.get('/books/?author=Alice', headers=auth_headers).json()
        assert data['total'] == 1
        assert data['items'][0]['author'] == 'Alice'

    def test_filter_by_author_case_insensitive(self, client, auth_headers):
        client.post('/books/', json=make_payload(author='Alice'), headers=auth_headers)
        data = client.get('/books/?author=alice', headers=auth_headers).json()
        assert data['total'] == 1

    def test_sort_by_title(self, client, auth_headers):
        client.post('/books/', json=make_payload(title='Zebra'), headers=auth_headers)
        client.post('/books/', json=make_payload(title='Apple'), headers=auth_headers)
        data = client.get('/books/?sort_by=title', headers=auth_headers).json()
        titles = [b['title'] for b in data['items']]
        assert titles == sorted(titles)

    def test_sort_by_year(self, client, auth_headers):
        client.post('/books/', json=make_payload(year=2000), headers=auth_headers)
        client.post('/books/', json=make_payload(title='B2', year=1990), headers=auth_headers)
        data = client.get('/books/?sort_by=year', headers=auth_headers).json()
        years = [b['year'] for b in data['items']]
        assert years == sorted(years)

    def test_invalid_limit_zero_returns_422(self, client, auth_headers):
        r = client.get('/books/?limit=0', headers=auth_headers)
        assert r.status_code == 422

    def test_invalid_limit_over_100_returns_422(self, client, auth_headers):
        r = client.get('/books/?limit=101', headers=auth_headers)
        assert r.status_code == 422

    def test_invalid_offset_negative_returns_422(self, client, auth_headers):
        r = client.get('/books/?offset=-1', headers=auth_headers)
        assert r.status_code == 422

    def test_invalid_status_returns_422(self, client, auth_headers):
        r = client.get('/books/?status=invalid', headers=auth_headers)
        assert r.status_code == 422

    def test_invalid_sort_by_returns_422(self, client, auth_headers):
        r = client.get('/books/?sort_by=invalid', headers=auth_headers)
        assert r.status_code == 422


# ===========================================================================
# GET /books/{id}
# ===========================================================================

class TestGetBookById:
    def test_returns_book(self, client, auth_headers):
        book_id = client.post('/books/', json=make_payload(), headers=auth_headers).json()['id']
        r = client.get(f'/books/{book_id}', headers=auth_headers)
        assert r.status_code == 200

    def test_returns_correct_fields(self, client, auth_headers):
        book_id = client.post('/books/', json=make_payload(), headers=auth_headers).json()['id']
        book = client.get(f'/books/{book_id}', headers=auth_headers).json()
        for field in ('id', 'title', 'author', 'description', 'status', 'year'):
            assert field in book

    def test_not_found_returns_404(self, client, auth_headers):
        r = client.get(f'/books/{uuid.uuid4()}', headers=auth_headers)
        assert r.status_code == 404

    def test_invalid_uuid_returns_422(self, client, auth_headers):
        r = client.get('/books/not-a-uuid', headers=auth_headers)
        assert r.status_code == 422

    def test_filter_by_status_match(self, client, auth_headers):
        book_id = client.post('/books/', json=make_payload(status='available'), headers=auth_headers).json()['id']
        r = client.get(f'/books/{book_id}?status=available', headers=auth_headers)
        assert r.status_code == 200

    def test_filter_by_status_no_match_returns_404(self, client, auth_headers):
        book_id = client.post('/books/', json=make_payload(status='available'), headers=auth_headers).json()['id']
        r = client.get(f'/books/{book_id}?status=issued', headers=auth_headers)
        assert r.status_code == 404

    def test_filter_by_author_match(self, client, auth_headers):
        book_id = client.post('/books/', json=make_payload(author='Alice'), headers=auth_headers).json()['id']
        r = client.get(f'/books/{book_id}?author=Alice', headers=auth_headers)
        assert r.status_code == 200

    def test_filter_by_author_no_match_returns_404(self, client, auth_headers):
        book_id = client.post('/books/', json=make_payload(author='Alice'), headers=auth_headers).json()['id']
        r = client.get(f'/books/{book_id}?author=Bob', headers=auth_headers)
        assert r.status_code == 404


# ===========================================================================
# POST /books/
# ===========================================================================

class TestCreateBook:
    def test_create_returns_201(self, client, auth_headers):
        r = client.post('/books/', json=make_payload(), headers=auth_headers)
        assert r.status_code == 201

    def test_response_contains_all_fields(self, client, auth_headers):
        r = client.post('/books/', json=make_payload(), headers=auth_headers)
        data = r.json()
        for field in ('id', 'title', 'author', 'description', 'status', 'year'):
            assert field in data

    def test_id_is_valid_uuid(self, client, auth_headers):
        r = client.post('/books/', json=make_payload(), headers=auth_headers)
        uuid.UUID(r.json()['id'])  # raises ValueError if invalid

    def test_default_status_is_available(self, client, auth_headers):
        payload = make_payload()
        del payload['status']
        r = client.post('/books/', json=payload, headers=auth_headers)
        assert r.json()['status'] == 'available'

    def test_status_issued(self, client, auth_headers):
        r = client.post('/books/', json=make_payload(status='issued'), headers=auth_headers)
        assert r.json()['status'] == 'issued'

    def test_description_optional(self, client, auth_headers):
        payload = make_payload()
        del payload['description']
        r = client.post('/books/', json=payload, headers=auth_headers)
        assert r.status_code == 201

    def test_missing_title_returns_422(self, client, auth_headers):
        payload = make_payload()
        del payload['title']
        r = client.post('/books/', json=payload, headers=auth_headers)
        assert r.status_code == 422

    def test_missing_author_returns_422(self, client, auth_headers):
        payload = make_payload()
        del payload['author']
        r = client.post('/books/', json=payload, headers=auth_headers)
        assert r.status_code == 422

    def test_missing_year_returns_422(self, client, auth_headers):
        payload = make_payload()
        del payload['year']
        r = client.post('/books/', json=payload, headers=auth_headers)
        assert r.status_code == 422

    def test_empty_body_returns_422(self, client, auth_headers):
        r = client.post('/books/', json={}, headers=auth_headers)
        assert r.status_code == 422

    def test_invalid_status_returns_422(self, client, auth_headers):
        r = client.post('/books/', json=make_payload(status='unknown'), headers=auth_headers)
        assert r.status_code == 422

    def test_year_too_small_returns_422(self, client, auth_headers):
        r = client.post('/books/', json=make_payload(year=999), headers=auth_headers)
        assert r.status_code == 422

    def test_year_too_large_returns_422(self, client, auth_headers):
        r = client.post('/books/', json=make_payload(year=2101), headers=auth_headers)
        assert r.status_code == 422

    def test_each_book_gets_unique_id(self, client, auth_headers):
        id1 = client.post('/books/', json=make_payload(), headers=auth_headers).json()['id']
        id2 = client.post('/books/', json=make_payload(title='B2'), headers=auth_headers).json()['id']
        assert id1 != id2


# ===========================================================================
# DELETE /books/{id}
# ===========================================================================

class TestDeleteBook:
    def test_delete_existing_returns_204(self, client, auth_headers):
        book_id = client.post('/books/', json=make_payload(), headers=auth_headers).json()['id']
        r = client.delete(f'/books/{book_id}', headers=auth_headers)
        assert r.status_code == 204

    def test_deleted_book_not_accessible(self, client, auth_headers):
        book_id = client.post('/books/', json=make_payload(), headers=auth_headers).json()['id']
        client.delete(f'/books/{book_id}', headers=auth_headers)
        r = client.get(f'/books/{book_id}', headers=auth_headers)
        assert r.status_code == 404

    def test_delete_nonexistent_returns_204(self, client, auth_headers):
        r = client.delete(f'/books/{uuid.uuid4()}', headers=auth_headers)
        assert r.status_code == 204

    def test_delete_invalid_uuid_returns_422(self, client, auth_headers):
        r = client.delete('/books/not-a-uuid', headers=auth_headers)
        assert r.status_code == 422

    def test_delete_twice_is_idempotent(self, client, auth_headers):
        book_id = client.post('/books/', json=make_payload(), headers=auth_headers).json()['id']
        client.delete(f'/books/{book_id}', headers=auth_headers)
        r = client.delete(f'/books/{book_id}', headers=auth_headers)
        assert r.status_code == 204

    def test_delete_does_not_affect_other_books(self, client, auth_headers):
        id1 = client.post('/books/', json=make_payload(), headers=auth_headers).json()['id']
        id2 = client.post('/books/', json=make_payload(title='B2'), headers=auth_headers).json()['id']
        client.delete(f'/books/{id1}', headers=auth_headers)
        r = client.get(f'/books/{id2}', headers=auth_headers)
        assert r.status_code == 200
