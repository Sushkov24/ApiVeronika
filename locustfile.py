"""
Lab 9 — Load testing with Locust.

Target endpoint: GET /books/
Each virtual user:
  1. Registers a unique account (on_start)
  2. Logs in and caches the JWT access token (on_start)
  3. Continuously calls GET /books/ with the token (@task)

Start the stack:
    docker-compose up --build

Open the Locust web UI:
    http://localhost:8089

Recommended settings for a demo run:
    Number of users : 20
    Spawn rate      : 5 users/sec
    Host            : http://api:8000   (pre-filled by docker-compose command)
"""

import uuid

from locust import HttpUser, between, task


class LibraryUser(HttpUser):
    """Simulated library API user that load-tests GET /books/."""

    # Random think-time between 1 and 3 seconds between requests
    wait_time = between(1, 3)

    # ------------------------------------------------------------------ #
    # Setup                                                               #
    # ------------------------------------------------------------------ #

    def on_start(self) -> None:
        """Register + login once per virtual user before load tasks begin."""
        username = f"lt_{uuid.uuid4().hex[:10]}"
        password = "loadtest_pw1"

        # Register (ignore 409 — username already exists on retry)
        self.client.post(
            "/auth/register",
            json={"username": username, "password": password},
            name="POST /auth/register [setup]",
        )

        # Login → save JWT token
        resp = self.client.post(
            "/auth/token",
            json={"username": username, "password": password},
            name="POST /auth/token [setup]",
        )
        token = resp.json().get("access_token", "")
        self.auth_headers = {"Authorization": f"Bearer {token}"}

    # ------------------------------------------------------------------ #
    # Load task                                                           #
    # ------------------------------------------------------------------ #

    @task
    def list_books(self) -> None:
        """GET /books/ — the single target endpoint under load."""
        self.client.get(
            "/books/",
            headers=self.auth_headers,
            name="GET /books/",
        )
