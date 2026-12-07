"""HTML pages of the board."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app import crud
from app.db import get_db
from app.templating import templates

router = APIRouter(include_in_schema=False)

DbSession = Annotated[Session, Depends(get_db)]


@router.get("/", response_class=HTMLResponse, name="board")
def board(request: Request, db: DbSession):
    tasks = crud.list_tasks(db)
    return templates.TemplateResponse(
        request,
        "board.html",
        {"columns": crud.group_by_status(tasks), "total": len(tasks)},
    )
