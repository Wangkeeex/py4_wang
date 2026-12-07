"""HTML pages of the board."""

from datetime import date
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Form,
    HTTPException,
    Query,
    Request,
    status,
)
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app import crud
from app.db import get_db
from app.models import Priority, Status, Task
from app.schemas import TaskIn, error_messages
from app.templating import templates

router = APIRouter(include_in_schema=False)

DbSession = Annotated[Session, Depends(get_db)]


def read_task_form(
    title: Annotated[str, Form()] = "",
    description: Annotated[str, Form()] = "",
    status_value: Annotated[str, Form(alias="status")] = "",
    priority: Annotated[str, Form()] = "",
    due_date: Annotated[str, Form()] = "",
) -> dict[str, str]:
    """Raw values of the task form, kept as typed to show them again."""
    return {
        "title": title,
        "description": description,
        "status": status_value,
        "priority": priority,
        "due_date": due_date,
    }


TaskForm = Annotated[dict[str, str], Depends(read_task_form)]


def _task_values(task: Task) -> dict[str, str]:
    return {
        "title": task.title,
        "description": task.description,
        "status": task.status.value,
        "priority": task.priority.value,
        "due_date": task.due_date.isoformat() if task.due_date else "",
    }


def _get_task_or_404(db: Session, task_id: int) -> Task:
    task = crud.get_task(db, task_id)
    if task is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found")
    return task


def _see_other(path: str) -> RedirectResponse:
    return RedirectResponse(path, status_code=status.HTTP_303_SEE_OTHER)


def _board_path(request: Request, task_id: int | None = None) -> str:
    path = request.app.url_path_for("board")
    return f"{path}#task-{task_id}" if task_id else path


def _task_path(request: Request, task: Task) -> str:
    return request.app.url_path_for("task_detail", task_id=task.id)


def _render_form(
    request: Request,
    values: dict[str, str],
    task: Task | None = None,
    errors: dict[str, str] | None = None,
    status_code: int = status.HTTP_200_OK,
) -> HTMLResponse:
    if task is None:
        context = {
            "heading": "New task",
            "action": request.app.url_path_for("create_task"),
            "submit_label": "Create task",
            "cancel_url": _board_path(request),
        }
    else:
        context = {
            "heading": "Edit task",
            "action": request.app.url_path_for("update_task", task_id=task.id),
            "submit_label": "Save changes",
            "cancel_url": _task_path(request, task),
        }
    context.update(task=task, values=values, errors=errors or {})
    return templates.TemplateResponse(
        request, "task_form.html", context, status_code=status_code
    )


@router.get("/", response_class=HTMLResponse, name="board")
def board(request: Request, db: DbSession, q: str = "", priority: str = ""):
    text = q.strip()
    priority_filter = Priority(priority) if priority in Priority else None
    tasks = crud.list_tasks(db, text=text, priority=priority_filter)
    today = date.today()
    stats = crud.board_stats(db, today)
    return templates.TemplateResponse(
        request,
        "board.html",
        {
            "columns": crud.group_by_status(tasks),
            "stats": stats,
            "today": today,
            "total": stats["total"],
            "shown": len(tasks),
            "q": text,
            "priority": priority_filter,
            "filtering": bool(text or priority_filter),
        },
    )


@router.get("/tasks/new", response_class=HTMLResponse, name="new_task")
def new_task(
    request: Request,
    initial_status: Annotated[str, Query(alias="status")] = "",
):
    if initial_status not in Status:
        initial_status = Status.TODO.value
    values = {
        "title": "",
        "description": "",
        "status": initial_status,
        "priority": Priority.MEDIUM.value,
        "due_date": "",
    }
    return _render_form(request, values)


@router.post("/tasks", response_class=HTMLResponse, name="create_task")
def create_task(request: Request, db: DbSession, values: TaskForm):
    try:
        data = TaskIn.model_validate(values)
    except ValidationError as error:
        return _render_form(
            request,
            values,
            errors=error_messages(error),
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
    task = crud.create_task(db, data)
    return _see_other(_board_path(request, task.id))


@router.get(
    "/tasks/{task_id}", response_class=HTMLResponse, name="task_detail"
)
def task_detail(request: Request, task_id: int, db: DbSession):
    task = _get_task_or_404(db, task_id)
    return templates.TemplateResponse(
        request, "task_detail.html", {"task": task}
    )


@router.get(
    "/tasks/{task_id}/edit", response_class=HTMLResponse, name="edit_task"
)
def edit_task(request: Request, task_id: int, db: DbSession):
    task = _get_task_or_404(db, task_id)
    return _render_form(request, _task_values(task), task=task)


@router.post(
    "/tasks/{task_id}/edit", response_class=HTMLResponse, name="update_task"
)
def update_task(
    request: Request, task_id: int, db: DbSession, values: TaskForm
):
    task = _get_task_or_404(db, task_id)
    try:
        data = TaskIn.model_validate(values)
    except ValidationError as error:
        return _render_form(
            request,
            values,
            task=task,
            errors=error_messages(error),
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
    crud.update_task(db, task, data)
    return _see_other(_task_path(request, task))


@router.post("/tasks/{task_id}/move", name="move_task")
def move_task(
    request: Request,
    task_id: int,
    db: DbSession,
    target: Annotated[str, Form(alias="status")] = "",
    back: Annotated[str, Form()] = "board",
):
    """Move a task to another column; `back` says which page to return to."""
    task = _get_task_or_404(db, task_id)
    if target not in Status:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown column"
        )
    crud.move_task(db, task, Status(target))
    if back == "task":
        return _see_other(_task_path(request, task))
    return _see_other(_board_path(request, task.id))


@router.post("/tasks/{task_id}/delete", name="delete_task")
def delete_task(request: Request, task_id: int, db: DbSession):
    task = _get_task_or_404(db, task_id)
    crud.delete_task(db, task)
    return _see_other(_board_path(request))
