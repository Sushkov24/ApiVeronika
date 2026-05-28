class TestRegister:
    def test_register_success(self, client):
        r = client.post('/auth/register', json={'username': 'user1', 'password': 'pass123'})
        assert r.status_code == 201
        assert r.json()['username'] == 'user1'

    def test_register_duplicate_returns_409(self, client):
        client.post('/auth/register', json={'username': 'user1', 'password': 'pass123'})
        r = client.post('/auth/register', json={'username': 'user1', 'password': 'pass123'})
        assert r.status_code == 409

    def test_register_short_username_returns_422(self, client):
        r = client.post('/auth/register', json={'username': 'ab', 'password': 'pass123'})
        assert r.status_code == 422

    def test_register_short_password_returns_422(self, client):
        r = client.post('/auth/register', json={'username': 'user1', 'password': '123'})
        assert r.status_code == 422


class TestLogin:
    def test_login_success(self, client):
        client.post('/auth/register', json={'username': 'user1', 'password': 'pass123'})
        r = client.post('/auth/token', json={'username': 'user1', 'password': 'pass123'})
        assert r.status_code == 200

    def test_login_returns_access_and_refresh_tokens(self, client):
        client.post('/auth/register', json={'username': 'user1', 'password': 'pass123'})
        r = client.post('/auth/token', json={'username': 'user1', 'password': 'pass123'})
        data = r.json()
        assert 'access_token' in data
        assert 'refresh_token' in data
        assert data['token_type'] == 'bearer'

    def test_login_invalid_password_returns_401(self, client):
        client.post('/auth/register', json={'username': 'user1', 'password': 'pass123'})
        r = client.post('/auth/token', json={'username': 'user1', 'password': 'wrongpass'})
        assert r.status_code == 401

    def test_login_nonexistent_user_returns_401(self, client):
        r = client.post('/auth/token', json={'username': 'nobody', 'password': 'pass123'})
        assert r.status_code == 401


class TestRefresh:
    def test_refresh_success(self, client):
        client.post('/auth/register', json={'username': 'user1', 'password': 'pass123'})
        tokens = client.post('/auth/token', json={'username': 'user1', 'password': 'pass123'}).json()
        r = client.post('/auth/token/refresh', json={'refresh_token': tokens['refresh_token']})
        assert r.status_code == 200

    def test_refresh_returns_new_tokens(self, client):
        client.post('/auth/register', json={'username': 'user1', 'password': 'pass123'})
        tokens = client.post('/auth/token', json={'username': 'user1', 'password': 'pass123'}).json()
        r = client.post('/auth/token/refresh', json={'refresh_token': tokens['refresh_token']})
        data = r.json()
        assert 'access_token' in data
        assert 'refresh_token' in data
        assert data['token_type'] == 'bearer'

    def test_refresh_invalid_token_returns_401(self, client):
        r = client.post('/auth/token/refresh', json={'refresh_token': 'not.a.valid.token'})
        assert r.status_code == 401

    def test_refresh_with_access_token_returns_401(self, client):
        client.post('/auth/register', json={'username': 'user1', 'password': 'pass123'})
        tokens = client.post('/auth/token', json={'username': 'user1', 'password': 'pass123'}).json()
        # access_token has type='access', not 'refresh' — must be rejected
        r = client.post('/auth/token/refresh', json={'refresh_token': tokens['access_token']})
        assert r.status_code == 401


class TestProtectedEndpoints:
    def test_books_without_token_returns_401(self, client):
        r = client.get('/books/')
        assert r.status_code == 401

    def test_books_with_invalid_token_returns_401(self, client):
        r = client.get('/books/', headers={'Authorization': 'Bearer invalid.token.value'})
        assert r.status_code == 401

    def test_books_with_refresh_token_returns_401(self, client):
        client.post('/auth/register', json={'username': 'user1', 'password': 'pass123'})
        tokens = client.post('/auth/token', json={'username': 'user1', 'password': 'pass123'}).json()
        r = client.get('/books/', headers={'Authorization': f'Bearer {tokens["refresh_token"]}'})
        assert r.status_code == 401
