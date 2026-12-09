"""HTML pages: boards, their lanes and tasks."""

from datetime import date, timedelta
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
from app.auth import CurrentUser, check_csrf
from app.db import get_db
from app.models import Board, Lane, Priority, Task, User
from app.schemas import BoardIn, LaneIn, LaneUpdate, TaskIn, error_messages
from app.templating import templates

router = APIRouter(include_in_schema=False, dependencies=[Depends(check_csrf)])

DbSession = Annotated[Session, Depends(get_db)]
UNPROCESSABLE = status.HTTP_422_UNPROCESSABLE_CONTENT

# Reminder windows on the boards page: days ahead and their label.
ATTENTION_WINDOWS = {1: "Today and tomorrow", 7: "Next 7 days"}


# Form readers: raw values are kept as typed to show them again.


def read_board_form(
    name: Annotated[str, Form()] = "",
    description: Annotated[str, Form()] = "",
) -> dict[str, str]:
    return {"name": name, "description": description}


def read_lane_form(
    name: Annotated[str, Form()] = "",
    is_done: Annotated[str, Form()] = "",
) -> dict[str, str]:
    return {"name": name, "is_done": is_done}


def read_task_form(
    title: Annotated[str, Form()] = "",
    description: Annotated[str, Form()] = "",
    lane_id: Annotated[str, Form()] = "",
    priority: Annotated[str, Form()] = "",
    due_date: Annotated[str, Form()] = "",
) -> dict[str, str]:
    return {
        "title": title,
        "description": description,
        "lane_id": lane_id,
        "priority": priority,
        "due_date": due_date,
    }


BoardForm = Annotated[dict[str, str], Depends(read_board_form)]
LaneForm = Annotated[dict[str, str], Depends(read_lane_form)]
TaskForm = Annotated[dict[str, str], Depends(read_task_form)]


# Helpers


def _board_or_404(db: Session, user: User, board_id: int) -> Board:
    board = crud.get_board(db, user, board_id)
    if board is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Board not found")
    return board


def _lane_or_404(db: Session, user: User, lane_id: int) -> Lane:
    lane = crud.get_lane(db, user, lane_id)
    if lane is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Lane not found")
    return lane


def _task_or_404(db: Session, user: User, task_id: int) -> Task:
    task = crud.get_task(db, user, task_id)
    if task is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found")
    return task


def _see_other(path: str) -> RedirectResponse:
    return RedirectResponse(path, status_code=status.HTTP_303_SEE_OTHER)


def _board_path(request: Request, board: Board, anchor: str = "") -> str:
    path = request.app.url_path_for("board", board_id=board.id)
    return f"{path}#{anchor}" if anchor else path


def _task_path(request: Request, task: Task) -> str:
    return request.app.url_path_for("task_detail", task_id=task.id)


def _lane_is_checked(values: dict[str, str]) -> dict:
    return {"name": values["name"], "is_done": values["is_done"] == "on"}


# Boards


@router.get("/", response_class=HTMLResponse, name="boards")
def boards(
    request: Request, db: DbSession, user: CurrentUser, within: int = 1
):
    """All boards, with the tasks that need attention on top. `within`
    picks the window: 1 is today and tomorrow, 7 the next week."""
    today = date.today()
    within = within if within in ATTENTION_WINDOWS else 1
    items = [
        (board, crud.board_stats(db, board, today))
        for board in crud.list_boards(db, user)
    ]
    due = crud.due_soon(db, user, today, within)
    return templates.TemplateResponse(
        request,
        "boards.html",
        {
            "items": items,
            "due": due,
            "groups": crud.group_due(due, today),
            "within": within,
            "windows": ATTENTION_WINDOWS,
            "has_tasks": any(stats["total"] for _, stats in items),
            "today": today,
        },
    )


def _attention_path(request: Request, within: str) -> str:
    path = request.app.url_path_for("boards")
    if within.isdigit() and int(within) in ATTENTION_WINDOWS:
        path += f"?within={within}"
    return path + "#attention"


@router.post("/tasks/{task_id}/complete", name="complete_task")
def complete_task(
    request: Request,
    task_id: int,
    db: DbSession,
    user: CurrentUser,
    within: Annotated[str, Form()] = "",
):
    """Move a task to the done lane of its board, from the reminders."""
    task = _task_or_404(db, user, task_id)
    lane = crud.done_lane(task.lane.board)
    if lane is None:
        raise HTTPException(UNPROCESSABLE, "The board has no done lane")
    crud.move_task(db, task, lane)
    return _see_other(_attention_path(request, within))


@router.post("/tasks/{task_id}/postpone", name="postpone_task")
def postpone_task(
    request: Request,
    task_id: int,
    db: DbSession,
    user: CurrentUser,
    days: Annotated[int, Form(ge=1, le=30)],
    within: Annotated[str, Form()] = "",
):
    """Give a task a new due date, `days` days from today."""
    task = _task_or_404(db, user, task_id)
    crud.postpone_task(db, task, date.today() + timedelta(days=days))
    return _see_other(_attention_path(request, within))


def _render_board_form(
    request: Request,
    values: dict[str, str],
    board: Board | None = None,
    errors: dict[str, str] | None = None,
    status_code: int = status.HTTP_200_OK,
    db: Session | None = None,
) -> HTMLResponse:
    if board is None:
        context = {
            "heading": "New board",
            "action": request.app.url_path_for("create_board"),
            "submit_label": "Create board",
            "cancel_url": request.app.url_path_for("boards"),
        }
    else:
        context = {
            "heading": "Edit board",
            "action": request.app.url_path_for(
                "update_board", board_id=board.id
            ),
            "submit_label": "Save changes",
            "cancel_url": _board_path(request, board),
            "task_count": crud.count_tasks(db, board) if db else 0,
        }
    context.update(board=board, values=values, errors=errors or {})
    return templates.TemplateResponse(
        request, "board_form.html", context, status_code=status_code
    )


@router.get("/boards/new", response_class=HTMLResponse, name="new_board")
def new_board(request: Request, user: CurrentUser):
    return _render_board_form(request, {"name": "", "description": ""})


@router.post("/boards", response_class=HTMLResponse, name="create_board")
def create_board(
    request: Request, db: DbSession, user: CurrentUser, values: BoardForm
):
    try:
        data = BoardIn.model_validate(values)
    except ValidationError as error:
        return _render_board_form(
            request,
            values,
            errors=error_messages(error),
            status_code=UNPROCESSABLE,
        )
    board = crud.create_board(db, user, data)
    return _see_other(_board_path(request, board))


@router.get("/boards/{board_id}", response_class=HTMLResponse, name="board")
def board_page(
    request: Request,
    board_id: int,
    db: DbSession,
    user: CurrentUser,
    q: str = "",
    priority: str = "",
):
    board = _board_or_404(db, user, board_id)
    return _render_board(request, db, board, q, priority)


def _render_board(
    request: Request,
    db: Session,
    board: Board,
    q: str = "",
    priority: str = "",
    lane_values: dict | None = None,
    lane_errors: dict[str, str] | None = None,
    status_code: int = status.HTTP_200_OK,
) -> HTMLResponse:
    text = q.strip()
    priority_filter = Priority(priority) if priority in Priority else None
    tasks = crud.list_tasks(db, board, text=text, priority=priority_filter)
    today = date.today()
    stats = crud.board_stats(db, board, today)
    return templates.TemplateResponse(
        request,
        "board.html",
        {
            "board": board,
            "columns": crud.group_by_lane(board, tasks),
            "stats": stats,
            "today": today,
            "total": stats["total"],
            "shown": len(tasks),
            "q": text,
            "priority": priority_filter,
            "filtering": bool(text or priority_filter),
            "lane_values": lane_values or {"name": ""},
            "lane_errors": lane_errors or {},
        },
        status_code=status_code,
    )


@router.get(
    "/boards/{board_id}/edit", response_class=HTMLResponse, name="edit_board"
)
def edit_board(
    request: Request, board_id: int, db: DbSession, user: CurrentUser
):
    board = _board_or_404(db, user, board_id)
    values = {"name": board.name, "description": board.description}
    return _render_board_form(request, values, board=board, db=db)


@router.post(
    "/boards/{board_id}/edit",
    response_class=HTMLResponse,
    name="update_board",
)
def update_board(
    request: Request,
    board_id: int,
    db: DbSession,
    user: CurrentUser,
    values: BoardForm,
):
    board = _board_or_404(db, user, board_id)
    try:
        data = BoardIn.model_validate(values)
    except ValidationError as error:
        return _render_board_form(
            request,
            values,
            board=board,
            errors=error_messages(error),
            status_code=UNPROCESSABLE,
            db=db,
        )
    crud.update_board(db, board, data)
    return _see_other(_board_path(request, board))


@router.post("/boards/{board_id}/delete", name="delete_board")
def delete_board(
    request: Request, board_id: int, db: DbSession, user: CurrentUser
):
    crud.delete_board(db, _board_or_404(db, user, board_id))
    return _see_other(request.app.url_path_for("boards"))


# Lanes


@router.post(
    "/boards/{board_id}/lanes",
    response_class=HTMLResponse,
    name="create_lane",
)
def create_lane(
    request: Request,
    board_id: int,
    db: DbSession,
    user: CurrentUser,
    values: LaneForm,
):
    board = _board_or_404(db, user, board_id)
    try:
        data = LaneIn.model_validate(_lane_is_checked(values))
    except ValidationError as error:
        return _render_board(
            request,
            db,
            board,
            lane_values=values,
            lane_errors=error_messages(error),
            status_code=UNPROCESSABLE,
        )
    lane = crud.create_lane(db, board, data)
    return _see_other(_board_path(request, board, f"lane-{lane.id}"))


def _render_lane_form(
    request: Request,
    lane: Lane,
    values: dict,
    errors: dict[str, str] | None = None,
    status_code: int = status.HTTP_200_OK,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "lane_form.html",
        {
            "lane": lane,
            "board": lane.board,
            "values": values,
            "errors": errors or {},
            "task_count": len(lane.tasks),
        },
        status_code=status_code,
    )


@router.get(
    "/lanes/{lane_id}/edit", response_class=HTMLResponse, name="edit_lane"
)
def edit_lane(
    request: Request, lane_id: int, db: DbSession, user: CurrentUser
):
    lane = _lane_or_404(db, user, lane_id)
    values = {"name": lane.name, "is_done": lane.is_done}
    return _render_lane_form(request, lane, values)


@router.post(
    "/lanes/{lane_id}/edit", response_class=HTMLResponse, name="update_lane"
)
def update_lane(
    request: Request,
    lane_id: int,
    db: DbSession,
    user: CurrentUser,
    values: LaneForm,
):
    lane = _lane_or_404(db, user, lane_id)
    checked = _lane_is_checked(values)
    try:
        data = LaneIn.model_validate(checked)
    except ValidationError as error:
        return _render_lane_form(
            request,
            lane,
            checked,
            errors=error_messages(error),
            status_code=UNPROCESSABLE,
        )
    crud.update_lane(db, lane, data)
    return _see_other(_board_path(request, lane.board, f"lane-{lane.id}"))


@router.post("/lanes/{lane_id}/move", name="move_lane")
def move_lane(
    request: Request,
    lane_id: int,
    db: DbSession,
    user: CurrentUser,
    direction: Annotated[str, Form()] = "",
):
    """Move a lane one place to the left or to the right."""
    lane = _lane_or_404(db, user, lane_id)
    steps = {"left": -1, "right": 1}
    if direction not in steps:
        raise HTTPException(UNPROCESSABLE, "Unknown direction")
    index = lane.board.lanes.index(lane) + steps[direction]
    if 0 <= index < len(lane.board.lanes):
        crud.update_lane(db, lane, LaneUpdate(position=index))
    return _see_other(_board_path(request, lane.board, f"lane-{lane.id}"))


@router.post("/lanes/{lane_id}/delete", name="delete_lane")
def delete_lane(
    request: Request, lane_id: int, db: DbSession, user: CurrentUser
):
    lane = _lane_or_404(db, user, lane_id)
    board = lane.board
    crud.delete_lane(db, lane)
    return _see_other(_board_path(request, board))


# Tasks


def _render_task_form(
    request: Request,
    board: Board,
    values: dict[str, str],
    task: Task | None = None,
    errors: dict[str, str] | None = None,
    status_code: int = status.HTTP_200_OK,
) -> HTMLResponse:
    if task is None:
        context = {
            "heading": "New task",
            "action": request.app.url_path_for(
                "create_task", board_id=board.id
            ),
            "submit_label": "Create task",
            "cancel_url": _board_path(request, board),
        }
    else:
        context = {
            "heading": "Edit task",
            "action": request.app.url_path_for("update_task", task_id=task.id),
            "submit_label": "Save changes",
            "cancel_url": _task_path(request, task),
        }
    context.update(board=board, task=task, values=values, errors=errors or {})
    return templates.TemplateResponse(
        request, "task_form.html", context, status_code=status_code
    )


def _validate_task(
    board: Board, values: dict[str, str]
) -> tuple[TaskIn | None, dict[str, str]]:
    """Check the form; the lane must be one of this board's lanes."""
    try:
        data = TaskIn.model_validate(values)
    except ValidationError as error:
        return None, error_messages(error)
    if data.lane_id not in {lane.id for lane in board.lanes}:
        return None, {"lane_id": "Choose one of the listed options."}
    return data, {}


@router.get(
    "/boards/{board_id}/tasks/new",
    response_class=HTMLResponse,
    name="new_task",
)
def new_task(
    request: Request,
    board_id: int,
    db: DbSession,
    user: CurrentUser,
    lane: Annotated[int | None, Query()] = None,
):
    board = _board_or_404(db, user, board_id)
    if not board.lanes:
        return _see_other(_board_path(request, board, "add-lane"))
    lane_ids = [item.id for item in board.lanes]
    values = {
        "title": "",
        "description": "",
        "lane_id": str(lane if lane in lane_ids else lane_ids[0]),
        "priority": Priority.MEDIUM.value,
        "due_date": "",
    }
    return _render_task_form(request, board, values)


@router.post(
    "/boards/{board_id}/tasks",
    response_class=HTMLResponse,
    name="create_task",
)
def create_task(
    request: Request,
    board_id: int,
    db: DbSession,
    user: CurrentUser,
    values: TaskForm,
):
    board = _board_or_404(db, user, board_id)
    data, errors = _validate_task(board, values)
    if data is None:
        return _render_task_form(
            request, board, values, errors=errors, status_code=UNPROCESSABLE
        )
    task = crud.create_task(db, data)
    return _see_other(_board_path(request, board, f"task-{task.id}"))


@router.get(
    "/tasks/{task_id}", response_class=HTMLResponse, name="task_detail"
)
def task_detail(
    request: Request, task_id: int, db: DbSession, user: CurrentUser
):
    task = _task_or_404(db, user, task_id)
    return templates.TemplateResponse(
        request, "task_detail.html", {"task": task, "board": task.lane.board}
    )


@router.get(
    "/tasks/{task_id}/edit", response_class=HTMLResponse, name="edit_task"
)
def edit_task(
    request: Request, task_id: int, db: DbSession, user: CurrentUser
):
    task = _task_or_404(db, user, task_id)
    values = {
        "title": task.title,
        "description": task.description,
        "lane_id": str(task.lane_id),
        "priority": task.priority.value,
        "due_date": task.due_date.isoformat() if task.due_date else "",
    }
    return _render_task_form(request, task.lane.board, values, task=task)


@router.post(
    "/tasks/{task_id}/edit", response_class=HTMLResponse, name="update_task"
)
def update_task(
    request: Request,
    task_id: int,
    db: DbSession,
    user: CurrentUser,
    values: TaskForm,
):
    task = _task_or_404(db, user, task_id)
    board = task.lane.board
    data, errors = _validate_task(board, values)
    if data is None:
        return _render_task_form(
            request,
            board,
            values,
            task=task,
            errors=errors,
            status_code=UNPROCESSABLE,
        )
    crud.update_task(db, task, data)
    return _see_other(_task_path(request, task))


@router.post("/tasks/{task_id}/move", name="move_task")
def move_task(
    request: Request,
    task_id: int,
    db: DbSession,
    user: CurrentUser,
    lane_id: Annotated[str, Form()] = "",
    back: Annotated[str, Form()] = "board",
):
    """Move a task to another lane; `back` says which page to return to."""
    task = _task_or_404(db, user, task_id)
    board = task.lane.board
    target = next(
        (lane for lane in board.lanes if str(lane.id) == lane_id), None
    )
    if target is None:
        raise HTTPException(UNPROCESSABLE, "Unknown lane")
    crud.move_task(db, task, target)
    if back == "task":
        return _see_other(_task_path(request, task))
    return _see_other(_board_path(request, board, f"task-{task.id}"))


@router.post("/tasks/{task_id}/delete", name="delete_task")
def delete_task(
    request: Request, task_id: int, db: DbSession, user: CurrentUser
):
    task = _task_or_404(db, user, task_id)
    board = task.lane.board
    crud.delete_task(db, task)
    return _see_other(_board_path(request, board))
