"""Jinja2 templates shared by the page routes."""

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.config import APP_DIR


def _url_helpers(request: Request) -> dict:
    """Give templates `url(...)`, which builds relative paths.

    Relative paths keep links and styles working when the app runs
    behind the HTTPS proxy of a hosting service.
    """
    return {"url": request.app.url_path_for}


templates = Jinja2Templates(
    directory=APP_DIR / "templates",
    context_processors=[_url_helpers],
)
