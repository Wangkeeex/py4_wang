"""The history of a task: every change is recorded, oldest first."""

from sqlalchemy import select

from app.db import SessionLocal
from app.models import TaskEvent
from tests.conftest import bearer, csrf


def _board_and_task(client, headers):
    board = client.post(
        "/api/boards", json={"name": "Work"}, headers=headers
    ).json()
    lanes = [lane["id"] for lane in board["lanes"]]
    task = client.post(
        "/api/tasks",
        json={"lane_id": lanes[0], "title": "Write report"},
        headers=headers,
    ).json()
    return lanes, task["id"]


def _history(client, headers, task_id):
    response = client.get(f"/api/tasks/{task_id}/history", headers=headers)
    assert response.status_code == 200
    return [(event["kind"], event["detail"]) for event in response.json()]


def test_new_task_starts_its_history(client, api_headers):
    _, task = _board_and_task(client, api_headers)
    assert _history(client, api_headers, task) == [
        ("created", "Added to To do")
    ]


def test_moves_finishing_and_reopening_are_recorded(client, api_headers):
    (todo, doing, done), task = _board_and_task(client, api_headers)
    url = f"/api/tasks/{task}"
    client.patch(url, json={"lane_id": doing}, headers=api_headers)
    client.patch(url, json={"lane_id": done}, headers=api_headers)
    client.patch(url, json={"lane_id": todo}, headers=api_headers)
    assert _history(client, api_headers, task)[1:] == [
        ("moved", "Moved from To do to In progress"),
        ("completed", "Finished: moved to Done"),
        ("reopened", "Reopened: moved to To do"),
    ]


def test_edits_name_the_changed_fields(client, api_headers):
    _, task = _board_and_task(client, api_headers)
    url = f"/api/tasks/{task}"
    client.patch(
        url,
        json={"title": "Write the report", "priority": "high"},
        headers=api_headers,
    )
    client.patch(url, json={"priority": "high"}, headers=api_headers)
    assert _history(client, api_headers, task)[1:] == [
        ("edited", "Changed title, priority")
    ]


def test_page_shows_the_timeline_newest_first(alice):
    board = alice.get("/api/boards").json()[0]
    lanes = alice.get(f"/api/boards/{board['id']}/lanes").json()
    task = alice.get(f"/api/boards/{board['id']}/tasks").json()[0]["id"]
    alice.post(
        f"/tasks/{task}/move",
        data={"csrf_token": csrf(alice, "/"), "lane_id": lanes[-1]["id"]},
    )
    page = alice.get(f"/tasks/{task}").text
    assert "History" in page
    finished = page.index("Finished: moved to Done")
    added = page.index("(example data)")
    assert finished < added


def test_history_is_private_and_needs_login(client):
    alice = bearer(client, "alice")
    _, task = _board_and_task(client, alice)
    bob = bearer(client, "bob")
    url = f"/api/tasks/{task}/history"
    assert client.get(url, headers=bob).status_code == 404
    assert client.get(url).status_code == 401
    assert (
        client.get("/api/tasks/999/history", headers=alice).status_code == 404
    )


def test_history_goes_with_its_task(client, api_headers):
    _, task = _board_and_task(client, api_headers)
    client.delete(f"/api/tasks/{task}", headers=api_headers)
    with SessionLocal() as db:
        assert (
            db.scalar(select(TaskEvent).where(TaskEvent.task_id == task))
            is None
        )
