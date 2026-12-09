"""Test setup: every test runs on a fresh temporary database.

The environment is set before the application is imported, so the
working database (kanban.db) is never opened.
"""

import os
import re
import tempfile
from pathlib import Path

_DB_DIR = tempfile.mkdtemp(prefix="kanban-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_DB_DIR, 'test.db').as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["SECURE_COOKIES"] = "0"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.auth import login_limiter  # noqa: E402
from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

PASSWORD = "correct horse"


@pytest.fixture(autouse=True)
def fresh_database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    login_limiter.reset()
    yield


@pytest.fixture
def client():
    with TestClient(app, follow_redirects=False) as test_client:
        yield test_client


def csrf(client: TestClient, path: str = "/login") -> str:
    """The form token of the client's session, read from a page."""
    page = client.get(path, follow_redirects=True).text
    return re.search(r'name="csrf-token" content="([^"]+)"', page).group(1)


def register(
    client: TestClient, username: str, password: str = PASSWORD, demo=True
):
    data = {
        "csrf_token": csrf(client, "/register"),
        "username": username,
        "password": password,
        "confirm": password,
    }
    if demo:
        data["demo"] = "on"
    return client.post("/register", data=data)


def login(client: TestClient, username: str, password: str = PASSWORD):
    return client.post(
        "/login",
        data={
            "csrf_token": csrf(client),
            "username": username,
            "password": password,
        },
    )


def post_form(client: TestClient, path: str, data: dict | None = None):
    """Send a site form with the session's token."""
    return client.post(
        path, data={"csrf_token": csrf(client, "/"), **(data or {})}
    )


def bearer(client: TestClient, username: str, password: str = PASSWORD):
    """Make an API account and return headers with its token."""
    created = client.post(
        "/api/users", json={"username": username, "password": password}
    )
    assert created.status_code == 201, created.text
    token = client.post(
        "/api/token", data={"username": username, "password": password}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def alice(client):
    """A signed-in site user with the demo boards."""
    assert register(client, "alice").status_code == 303
    return client


@pytest.fixture
def api_headers(client):
    return bearer(client, "apiuser")
