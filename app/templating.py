"""Jinja2 templates shared by the page routes."""

from datetime import date, datetime

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.config import APP_DIR
from app.models import Priority, Status, Task


def _url_helpers(request: Request) -> dict:
    """Give templates `url(...)`, which builds relative paths.

    Relative paths keep links and styles working when the app runs
    behind the HTTPS proxy of a hosting service.
    """
    return {"url": request.app.url_path_for}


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


templates = Jinja2Templates(
    directory=APP_DIR / "templates",
    context_processors=[_url_helpers],
)
templates.env.globals.update(
    Priority=Priority,
    Status=Status,
    due_badge=due_badge,
)
templates.env.filters["day"] = format_day
templates.env.filters["moment"] = format_moment
