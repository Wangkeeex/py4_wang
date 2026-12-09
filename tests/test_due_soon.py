"""Tasks that need attention: overdue or due soon, on all boards."""

from datetime import date, timedelta

from tests.conftest import bearer, register


def _day(offset: int) -> str:
    return (date.today() + timedelta(days=offset)).isoformat()


def _make_tasks(client, headers):
    board = client.post(
        "/api/boards", json={"name": "Work"}, headers=headers
    ).json()
    todo, _, done = (lane["id"] for lane in board["lanes"])
    tasks = [
        (todo, "Overdue", -2, "low"),
        (todo, "Today", 0, "high"),
        (todo, "Tomorrow", 1, "medium"),
        (todo, "Next week", 7, "high"),
        (done, "Finished late", -3, "high"),
        (todo, "No date", None, "high"),
    ]
    for lane, title, offset, priority in tasks:
        body = {"lane_id": lane, "title": title, "priority": priority}
        if offset is not None:
            body["due_date"] = _day(offset)
        client.post("/api/tasks", json=body, headers=headers)


def test_due_lists_overdue_today_and_tomorrow(client, api_headers):
    _make_tasks(client, api_headers)
    response = client.get("/api/tasks/due", headers=api_headers)
    assert response.status_code == 200
    titles = [task["title"] for task in response.json()]
    assert titles == ["Overdue", "Today", "Tomorrow"]


def test_due_window_can_be_widened(client, api_headers):
    _make_tasks(client, api_headers)
    response = client.get(
        "/api/tasks/due", params={"within_days": 7}, headers=api_headers
    )
    titles = [task["title"] for task in response.json()]
    assert titles == ["Overdue", "Today", "Tomorrow", "Next week"]
    today_only = client.get(
        "/api/tasks/due", params={"within_days": 0}, headers=api_headers
    )
    assert [task["title"] for task in today_only.json()] == [
        "Overdue",
        "Today",
    ]


def test_due_checks_its_input_and_login(client, api_headers):
    assert client.get("/api/tasks/due").status_code == 401
    bad = client.get(
        "/api/tasks/due", params={"within_days": -1}, headers=api_headers
    )
    assert bad.status_code == 422


def test_due_shows_only_own_tasks(client, api_headers):
    _make_tasks(client, api_headers)
    other = bearer(client, "other")
    assert client.get("/api/tasks/due", headers=other).json() == []


def test_boards_page_shows_tasks_that_need_attention(alice):
    page = alice.get("/").text
    assert "Needs attention" in page
    assert "Design the database tables" in page
    assert "Style the board page" in page
    assert "Prepare a short demo" not in page.split("board-list")[0]


def test_boards_page_without_urgent_tasks_has_no_strip(client):
    register(client, "calm", demo=False)
    assert "Needs attention" not in client.get("/").text
