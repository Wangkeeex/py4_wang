"""Startup creates private templates, and registration copies them."""

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import DEMO_OWNER_USERNAME, Board, Lane, Task, TaskEvent, User
from tests.conftest import PASSWORD, login, register


def test_empty_database_is_seeded_only_once():
    Base.metadata.drop_all(engine)
    models = (User, Board, Lane, Task, TaskEvent)
    with TestClient(app) as client, SessionLocal() as db:
        assert list(db.scalars(select(User.username))) == [DEMO_OWNER_USERNAME]
        original_ids = [set(db.scalars(select(model.id))) for model in models]
        assert [len(ids) for ids in original_ids] == [1, 2, 6, 10, 10]
        assert client.get("/api/health").json() == {
            "status": "ok",
            "boards": 0,
        }

    with TestClient(app), SessionLocal() as db:
        assert [
            set(db.scalars(select(model.id))) for model in models
        ] == original_ids


def test_registration_copies_stored_templates_to_each_user(client):
    with SessionLocal.begin() as db:
        owner = db.scalar(
            select(User).where(User.username == DEMO_OWNER_USERNAME)
        )
        source = owner.boards[0].lanes[0].tasks[0]
        owner.created_at -= timedelta(days=14)
        source.title = "Stored example"
        source.due_date = owner.created_at.date() + timedelta(days=3)
        source_id = source.id
        source_board_id = source.board_id

    assert register(client, "alice").status_code == 303
    with TestClient(app, follow_redirects=False) as bob:
        assert register(bob, "bob").status_code == 303
        copies = []
        for account in (client, bob):
            boards = account.get("/api/boards").json()
            assert len(boards) == 2
            tasks = account.get(f"/api/boards/{boards[0]['id']}/tasks").json()
            example = next(
                task for task in tasks if task["title"] == "Stored example"
            )
            assert date.fromisoformat(
                example["due_date"]
            ) == date.today() + timedelta(days=3)
            assert (
                account.get(f"/api/boards/{source_board_id}").status_code
                == 404
            )
            copies.append(example["id"])

        alice_id, bob_id = copies
        assert len({alice_id, bob_id, source_id}) == 3
        patch = {"title": "Alice's edit"}
        assert (
            bob.patch(f"/api/tasks/{alice_id}", json=patch).status_code == 404
        )
        assert (
            client.patch(f"/api/tasks/{alice_id}", json=patch).status_code
            == 200
        )
        assert (
            bob.get(f"/api/tasks/{bob_id}").json()["title"] == "Stored example"
        )

    with SessionLocal() as db:
        assert db.get(Task, source_id).title == "Stored example"


def test_system_owner_cannot_register_or_sign_in(client):
    assert register(client, DEMO_OWNER_USERNAME).status_code == 422
    assert login(client, DEMO_OWNER_USERNAME).status_code == 401
    credentials = {"username": DEMO_OWNER_USERNAME, "password": PASSWORD}
    assert client.post("/api/users", json=credentials).status_code == 422
    assert client.post("/api/token", data=credentials).status_code == 401
