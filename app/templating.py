"""Jinja2 templates shared by the page routes."""

from datetime import date, datetime

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.auth import csrf_token
from app.config import APP_DIR
from app.models import Priority, Task


def _request_helpers(request: Request) -> dict:
    """Give every template the helpers it needs.

    `url(...)` builds relative paths, which keep links and styles working
    behind the HTTPS proxy of a hosting service. `current_user` is the
    signed-in user or None, and `csrf_token` goes into every form.
    """
    return {
        "url": request.app.url_path_for,
        "current_user": getattr(request.state, "user", None),
        "csrf_token": csrf_token(request),
    }


def format_day(value: date) -> str:
    if value.year == date.today().year:
        return f"{value.day} {value:%b}"
    return f"{value.day} {value:%b %Y}"


def format_moment(value: datetime) -> str:
    """Show a stored UTC time, e.g. "7 Dec 2026, 14:05 UTC"."""
    return f"{value.day} {value:%b %Y, %H:%M} UTC"


def due_badge(task: Task) -> dict[str, str] | None:
    """Text and colour tone of the due date chip on a task card."""
    if task.due_date is None:
        return None
    day = format_day(task.due_date)
    days_left = (task.due_date - date.today()).days
    if task.is_done:
        return {"label": day, "tone": "muted"}
    if days_left < 0:
        return {"label": f"Overdue · {day}", "tone": "danger"}
    if days_left == 0:
        return {"label": "Due today", "tone": "warning"}
    if days_left == 1:
        return {"label": "Due tomorrow", "tone": "warning"}
    return {"label": day, "tone": "muted"}


def due_phrase(task: Task) -> str:
    """How urgent a due task is, in words: "3 days late", "Tomorrow"."""
    days = task.days_left
    if days is None:
        return ""
    if days < -1:
        return f"{-days} days late"
    if days == -1:
        return "1 day late"
    if days == 0:
        return "Due today"
    if days == 1:
        return "Due tomorrow"
    return f"Due {task.due_date:%a}, {format_day(task.due_date)}"


templates = Jinja2Templates(
    directory=APP_DIR / "templates",
    context_processors=[_request_helpers],
)
templates.env.globals.update(
    Priority=Priority,
    due_badge=due_badge,
    due_phrase=due_phrase,
)
templates.env.filters["day"] = format_day
templates.env.filters["moment"] = format_moment
