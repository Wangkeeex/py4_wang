"""The site's pages for a signed-in user: boards, lanes and tasks."""

import re

from tests.conftest import post_form


def _ids(text: str, kind: str) -> list[int]:
    return [int(value) for value in re.findall(rf'href="/{kind}/(\d+)"', text)]


def test_boards_page_lists_own_boards(alice):
    page = alice.get("/")
    assert page.status_code == 200
    assert "Lab 4 · Kanban board" in page.text
    assert "Exam session" in page.text


def test_create_edit_and_delete_a_board(alice):
    created = post_form(alice, "/boards", {"name": "Thesis"})
    assert created.status_code == 303
    path = created.headers["location"]
    assert "Thesis" in alice.get(path).text
    assert post_form(alice, "/boards", {"name": " "}).status_code == 422
    assert (
        post_form(alice, f"{path}/edit", {"name": "Thesis 2"}).status_code
        == 303
    )
    assert "Thesis 2" in alice.get(path).text
    assert post_form(alice, f"{path}/delete").status_code == 303
    assert alice.get(path).status_code == 404


def test_task_life_on_the_board(alice):
    board = alice.get("/api/boards").json()[0]
    lanes = alice.get(f"/api/boards/{board['id']}/lanes").json()
    first, last = lanes[0]["id"], lanes[-1]["id"]
    created = post_form(
        alice,
        f"/boards/{board['id']}/tasks",
        {"title": "From a form", "lane_id": str(first), "priority": "high"},
    )
    assert created.status_code == 303
    task_id = int(created.headers["location"].split("#task-")[1])
    assert "From a form" in alice.get(f"/tasks/{task_id}").text

    invalid = post_form(
        alice,
        f"/boards/{board['id']}/tasks",
        {"title": "", "lane_id": str(first), "priority": "high"},
    )
    assert invalid.status_code == 422
    assert "This field is required." in invalid.text

    moved = post_form(alice, f"/tasks/{task_id}/move", {"lane_id": str(last)})
    assert moved.headers["location"] == f"/boards/{board['id']}#task-{task_id}"
    assert post_form(alice, f"/tasks/{task_id}/delete").status_code == 303
    assert alice.get(f"/tasks/{task_id}").status_code == 404


def test_lanes_can_be_added_and_deleted(alice):
    board = alice.get("/api/boards").json()[0]["id"]
    added = post_form(alice, f"/boards/{board}/lanes", {"name": "Review"})
    assert added.status_code == 303
    lane = int(added.headers["location"].split("#lane-")[1])
    assert "Review</h2>" in alice.get(f"/boards/{board}").text
    assert post_form(alice, f"/lanes/{lane}/delete").status_code == 303
    assert "Review</h2>" not in alice.get(f"/boards/{board}").text


def test_missing_pages_answer_404(alice):
    for path in (
        "/boards/999",
        "/tasks/999",
        "/lanes/999/edit",
        "/boards/abc",
    ):
        response = alice.get(path)
        assert response.status_code == 404
        assert "Page not found" in response.text


def test_forms_post_to_pages_not_to_the_api(alice):
    """Every form on the site sends to a page address, never to /api."""
    board = alice.get("/api/boards").json()[0]["id"]
    lane = alice.get(f"/api/boards/{board}/lanes").json()[0]["id"]
    task = alice.get(f"/api/boards/{board}/tasks").json()[0]["id"]
    pages = [
        "/",
        "/boards/new",
        f"/boards/{board}",
        f"/boards/{board}/edit",
        f"/boards/{board}/tasks/new",
        f"/lanes/{lane}/edit",
        f"/tasks/{task}",
        f"/tasks/{task}/edit",
        "/account",
    ]
    for path in pages:
        text = alice.get(path).text
        actions = re.findall(r'action="([^"]+)"', text)
        assert actions, path
        assert not [a for a in actions if a.startswith("/api")], path
