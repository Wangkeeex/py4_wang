"""The JSON API: authentication, CRUD, status codes and cascades."""

import pytest

from app.db import SessionLocal
from app.models import Lane, Task
from tests.conftest import PASSWORD, csrf


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/api/boards"),
        ("post", "/api/boards"),
        ("get", "/api/boards/1"),
        ("patch", "/api/lanes/1"),
        ("put", "/api/tasks/1"),
        ("delete", "/api/tasks/1"),
        ("get", "/api/me"),
    ],
)
def test_api_needs_login(client, method, path):
    response = client.request(method, path, json={})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_health_is_public(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_register_through_the_api(client):
    created = client.post(
        "/api/users", json={"username": "carol", "password": PASSWORD}
    )
    assert created.status_code == 201
    assert created.json()["username"] == "carol"
    assert "password" not in created.text
    taken = client.post(
        "/api/users", json={"username": "Carol", "password": PASSWORD}
    )
    assert taken.status_code == 409
    invalid = client.post("/api/users", json={"username": "x", "password": ""})
    assert invalid.status_code == 422


def test_token_login(client, api_headers):
    me = client.get("/api/me", headers=api_headers)
    assert me.status_code == 200
    assert me.json()["username"] == "apiuser"
    wrong = client.post(
        "/api/token", data={"username": "apiuser", "password": "wrong"}
    )
    assert wrong.status_code == 401
    bad = client.get("/api/me", headers={"Authorization": "Bearer kb_nope"})
    assert bad.status_code == 401


def test_site_session_works_for_the_api(alice):
    response = alice.get("/api/me")
    assert response.status_code == 200
    assert response.json()["username"] == "alice"


def test_board_crud(client, api_headers):
    created = client.post(
        "/api/boards", json={"name": "Thesis"}, headers=api_headers
    )
    assert created.status_code == 201
    board = created.json()
    assert [lane["name"] for lane in board["lanes"]] == [
        "To do",
        "In progress",
        "Done",
    ]
    url = f"/api/boards/{board['id']}"
    assert client.get(url, headers=api_headers).json()["name"] == "Thesis"
    patched = client.patch(
        url, json={"description": "Chapters"}, headers=api_headers
    )
    assert patched.status_code == 200
    assert patched.json()["name"] == "Thesis"
    replaced = client.put(url, json={"name": "Thesis 2"}, headers=api_headers)
    assert replaced.status_code == 200
    assert replaced.json()["description"] == ""
    assert client.delete(url, headers=api_headers).status_code == 204
    assert client.get(url, headers=api_headers).status_code == 404


def test_lane_and_task_crud(client, api_headers):
    board = client.post(
        "/api/boards", json={"name": "Work"}, headers=api_headers
    ).json()
    todo, _, done = (lane["id"] for lane in board["lanes"])
    lane = client.post(
        f"/api/boards/{board['id']}/lanes",
        json={"name": "Review"},
        headers=api_headers,
    )
    assert lane.status_code == 201
    moved = client.patch(
        f"/api/lanes/{lane.json()['id']}",
        json={"position": 0},
        headers=api_headers,
    )
    assert moved.json()["position"] == 0

    task = client.post(
        "/api/tasks",
        json={"lane_id": todo, "title": "Write tests", "priority": "high"},
        headers=api_headers,
    )
    assert task.status_code == 201
    url = f"/api/tasks/{task.json()['id']}"
    assert (
        client.get(url, headers=api_headers).json()["title"] == "Write tests"
    )
    finished = client.patch(url, json={"lane_id": done}, headers=api_headers)
    assert finished.json()["is_done"] is True
    replaced = client.put(
        url, json={"lane_id": todo, "title": "Rewrite"}, headers=api_headers
    )
    assert replaced.json()["priority"] == "medium"
    assert client.delete(url, headers=api_headers).status_code == 204
    assert client.get(url, headers=api_headers).status_code == 404


def test_missing_records_answer_404(client, api_headers):
    for path in ("/api/boards/999", "/api/lanes/999", "/api/tasks/999"):
        response = client.get(path, headers=api_headers)
        assert response.status_code == 404
        assert "not found" in response.json()["detail"]
    assert (
        client.delete("/api/boards/999", headers=api_headers).status_code
        == 404
    )


def test_invalid_data_answers_422(client, api_headers):
    board = client.post(
        "/api/boards", json={"name": "Work"}, headers=api_headers
    ).json()
    lane = board["lanes"][0]["id"]
    cases = [
        ("/api/boards", {"name": ""}),
        ("/api/boards", {}),
        ("/api/tasks", {"lane_id": lane, "title": ""}),
        ("/api/tasks", {"lane_id": lane, "title": "x", "priority": "urgent"}),
        ("/api/tasks", {"lane_id": lane, "title": "x", "due_date": "soon"}),
        ("/api/tasks", {"lane_id": 999, "title": "x"}),
    ]
    for path, body in cases:
        response = client.post(path, json=body, headers=api_headers)
        assert response.status_code == 422, (path, body)


def test_deleting_a_board_leaves_no_orphans(client, api_headers):
    board = client.post(
        "/api/boards", json={"name": "Work"}, headers=api_headers
    ).json()
    lane_ids = [lane["id"] for lane in board["lanes"]]
    task_ids = []
    for lane_id in lane_ids:
        created = client.post(
            "/api/tasks",
            json={"lane_id": lane_id, "title": "Note"},
            headers=api_headers,
        )
        task_ids.append(created.json()["id"])
    client.delete(f"/api/boards/{board['id']}", headers=api_headers)
    with SessionLocal() as db:
        assert all(db.get(Lane, lane_id) is None for lane_id in lane_ids)
        assert all(db.get(Task, task_id) is None for task_id in task_ids)


def test_revoked_token_stops_working(alice):
    page = alice.post(
        "/account/tokens",
        data={"csrf_token": csrf(alice, "/account"), "name": "Script"},
    )
    assert page.status_code == 303
    token = (
        alice.get("/account").text.split('id="new-token">')[1].split("<")[0]
    )
    assert 'id="new-token"' not in alice.get("/account").text
    headers = {"Authorization": f"Bearer {token}"}
    assert alice.get("/api/me", headers=headers).status_code == 200
    token_id = (
        alice.get("/account").text.split("/account/tokens/")[1].split("/")[0]
    )
    alice.post(
        f"/account/tokens/{token_id}/delete",
        data={"csrf_token": csrf(alice, "/account")},
    )
    alice.post("/logout", data={"csrf_token": csrf(alice, "/")})
    assert alice.get("/api/me", headers=headers).status_code == 401
