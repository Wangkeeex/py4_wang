"""Tasks that need attention: overdue or due soon, on all boards."""

from datetime import date, timedelta

from tests.conftest import bearer, csrf, register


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


def test_due_says_where_and_how_late(client, api_headers):
    _make_tasks(client, api_headers)
    first = client.get("/api/tasks/due", headers=api_headers).json()[0]
    assert first["title"] == "Overdue"
    assert first["days_left"] == -2
    assert first["board_name"] == "Work"
    assert first["lane_name"] == "To do"


def test_boards_page_groups_tasks_that_need_attention(alice):
    page = alice.get("/").text
    attention = page.split('class="board-list"')[0]
    assert "Needs attention" in attention
    overdue = attention.split('id="group-overdue"')[1].split("</section>")[0]
    today = attention.split('id="group-today"')[1].split("</section>")[0]
    assert "Design the database tables" in overdue
    assert "1 day late" in overdue
    assert "Style the board page" in today
    assert "Prepare a short demo" not in attention


def test_window_shows_the_next_week(alice):
    page = alice.get("/?within=7").text.split('class="board-list"')[0]
    assert "Coming up" in page
    assert "Prepare a short demo" in page
    assert "Write the README" in page


def test_mark_done_from_the_reminders(alice):
    task = alice.get("/api/tasks/due").json()[0]
    response = alice.post(
        f"/tasks/{task['id']}/complete",
        data={"csrf_token": csrf(alice, "/"), "within": "7"},
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/?within=7#attention"
    assert alice.get(f"/api/tasks/{task['id']}").json()["is_done"] is True
    due_ids = [item["id"] for item in alice.get("/api/tasks/due").json()]
    assert task["id"] not in due_ids


def test_postpone_from_the_reminders(alice):
    task = alice.get("/api/tasks/due").json()[0]
    response = alice.post(
        f"/tasks/{task['id']}/postpone",
        data={"csrf_token": csrf(alice, "/"), "days": "7"},
    )
    assert response.headers["location"] == "/#attention"
    updated = alice.get(f"/api/tasks/{task['id']}").json()
    assert updated["due_date"] == _day(7)
    bad = alice.post(
        f"/tasks/{task['id']}/postpone",
        data={"csrf_token": csrf(alice, "/"), "days": "0"},
    )
    assert bad.status_code == 404


def test_reminder_actions_hide_other_users_tasks(client):
    register(client, "alice")
    task = client.get("/api/tasks/due").json()[0]["id"]
    client.post("/logout", data={"csrf_token": csrf(client, "/")})
    register(client, "bob")
    token = csrf(client, "/")
    assert (
        client.post(
            f"/tasks/{task}/complete", data={"csrf_token": token}
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/tasks/{task}/postpone", data={"csrf_token": token, "days": "1"}
        ).status_code
        == 404
    )


def test_top_bar_counts_urgent_tasks_on_every_page(alice):
    for path in ("/", "/account"):
        page = alice.get(path).text
        assert 'class="urgent-badge"' in page
        assert "2 tasks overdue or due today" in page


def test_all_clear_when_nothing_is_due(client):
    register(client, "calm", demo=False)
    token = csrf(client, "/")
    created = client.post(
        "/boards", data={"csrf_token": token, "name": "Quiet"}
    )
    board = created.headers["location"].rsplit("/", 1)[1]
    lane = client.get(f"/api/boards/{board}/lanes").json()[0]["id"]
    client.post("/api/tasks", json={"lane_id": lane, "title": "Someday"})
    page = client.get("/").text
    assert "All clear" in page
    assert 'class="urgent-badge"' not in page


def test_no_reminders_without_tasks(client):
    register(client, "empty", demo=False)
    assert "Needs attention" not in client.get("/").text
