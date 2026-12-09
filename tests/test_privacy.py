"""Each user sees and changes only their own boards, lanes and tasks."""

from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import bearer, csrf, register


def _first_board(client, headers):
    board = client.get("/api/boards", headers=headers).json()[0]
    return client.get(f"/api/boards/{board['id']}", headers=headers).json()


def test_api_hides_other_users_records(client):
    alice = bearer(client, "alice")
    bob = bearer(client, "bob")
    board = client.post(
        "/api/boards", json={"name": "Alice's"}, headers=alice
    ).json()
    lane = board["lanes"][0]["id"]
    task = client.post(
        "/api/tasks", json={"lane_id": lane, "title": "Private"}, headers=alice
    ).json()

    assert client.get("/api/boards", headers=bob).json() == []
    for path in (
        f"/api/boards/{board['id']}",
        f"/api/lanes/{lane}",
        f"/api/tasks/{task['id']}",
        f"/api/boards/{board['id']}/tasks",
    ):
        assert client.get(path, headers=bob).status_code == 404, path
    assert (
        client.patch(
            f"/api/tasks/{task['id']}", json={"title": "Mine"}, headers=bob
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/api/boards/{board['id']}", headers=bob).status_code
        == 404
    )
    assert (
        client.post(
            "/api/tasks",
            json={"lane_id": lane, "title": "Sneaky"},
            headers=bob,
        ).status_code
        == 422
    )
    assert (
        client.get(f"/api/tasks/{task['id']}", headers=alice).json()["title"]
        == "Private"
    )


def test_task_cannot_move_into_another_users_lane(client):
    alice = bearer(client, "alice")
    bob = bearer(client, "bob")
    own = client.post("/api/boards", json={"name": "A"}, headers=alice).json()
    other = client.post("/api/boards", json={"name": "B"}, headers=bob).json()
    task = client.post(
        "/api/tasks",
        json={"lane_id": own["lanes"][0]["id"], "title": "Stay"},
        headers=alice,
    ).json()
    response = client.patch(
        f"/api/tasks/{task['id']}",
        json={"lane_id": other["lanes"][0]["id"]},
        headers=alice,
    )
    assert response.status_code == 422


def test_pages_hide_other_users_records(client):
    register(client, "alice")
    alice_board = client.get("/api/boards").json()[0]["id"]
    alice_task = client.get(f"/api/boards/{alice_board}/tasks").json()[0]["id"]

    with TestClient(app, follow_redirects=False) as bob:
        register(bob, "bob")
        token = csrf(bob, "/")
        assert bob.get(f"/boards/{alice_board}").status_code == 404
        assert bob.get(f"/boards/{alice_board}/edit").status_code == 404
        assert bob.get(f"/tasks/{alice_task}").status_code == 404
        assert bob.get(f"/tasks/{alice_task}/edit").status_code == 404
        deleted = bob.post(
            f"/boards/{alice_board}/delete", data={"csrf_token": token}
        )
        assert deleted.status_code == 404
        moved = bob.post(
            f"/tasks/{alice_task}/delete", data={"csrf_token": token}
        )
        assert moved.status_code == 404
        assert "Lab 4" in bob.get("/").text

    assert client.get(f"/boards/{alice_board}").status_code == 200
    assert client.get(f"/tasks/{alice_task}").status_code == 200


def test_search_finds_only_own_tasks(client):
    alice = bearer(client, "alice")
    bob = bearer(client, "bob")
    for headers, title in ((alice, "Alpha secret"), (bob, "Bravo secret")):
        board = client.post(
            "/api/boards", json={"name": "B"}, headers=headers
        ).json()
        client.post(
            "/api/tasks",
            json={"lane_id": board["lanes"][0]["id"], "title": title},
            headers=headers,
        )
    board = client.get("/api/boards", headers=alice).json()[0]
    found = client.get(
        f"/api/boards/{board['id']}/tasks",
        params={"q": "secret"},
        headers=alice,
    ).json()
    assert [task["title"] for task in found] == ["Alpha secret"]
