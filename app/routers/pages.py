"""HTML pages of the board."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.templating import templates

router = APIRouter(include_in_schema=False)


@router.get("/", response_class=HTMLResponse, name="board")
def board(request: Request):
    return templates.TemplateResponse(request, "board.html", {})
