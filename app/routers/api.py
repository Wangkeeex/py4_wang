"""JSON API under /api: the same boards, lanes and tasks as the pages."""

from datetime import date
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
)
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app import crud
from app.auth import (
    ApiUser,
    authenticate,
    create_token,
    find_user,
    login_limiter,
)
from app.db import get_db
from app.models import Board, Lane, Priority, Task, User
from app.schemas import (
    BoardDetailOut,
    BoardIn,
    BoardOut,
    BoardUpdate,
    DueTaskOut,
    HealthOut,
    LaneIn,
    LaneOut,
    LaneUpdate,
    TaskEventOut,
    TaskIn,
    TaskOut,
    TaskUpdate,
    TokenOut,
    UserIn,
    UserOut,
)

router = APIRouter(prefix="/api")

DbSession = Annotated[Session, Depends(get_db)]

_NOT_FOUND = {status.HTTP_404_NOT_FOUND: {"description": "Not found"}}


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


def _lane_for_task(db: Session, user: User, lane_id: int) -> Lane:
    """A lane named in a request body must exist: otherwise 422."""
    lane = crud.get_lane(db, user, lane_id)
    if lane is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Lane {lane_id} does not exist",
        )
    return lane


@router.get("/health", tags=["service"])
def health(db: DbSession) -> HealthOut:
    """The service is up and the database answers."""
    return HealthOut(status="ok", boards=crud.count_boards(db))


# Accounts


@router.post(
    "/users",
    status_code=status.HTTP_201_CREATED,
    tags=["auth"],
    responses={409: {"description": "The name is taken"}},
)
def register(data: UserIn, db: DbSession) -> UserOut:
    """Create an account. It starts empty; the site adds demo boards."""
    if find_user(db, data.username) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "This name is taken")
    return crud.create_user(db, data.username, data.password)


@router.post(
    "/token",
    tags=["auth"],
    responses={
        401: {"description": "Wrong name or password"},
        429: {"description": "Too many wrong passwords"},
    },
)
def issue_token(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession
) -> TokenOut:
    """Sign in with a name and a password and get a personal token.

    Send it as `Authorization: Bearer <token>`. The **Authorize** button
    of this page does all of this for you."""
    if login_limiter.blocked(form.username):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many wrong passwords. Try again in a few minutes.",
        )
    user = authenticate(db, form.username, form.password)
    if user is None:
        login_limiter.failed(form.username)
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Wrong name or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    login_limiter.succeeded(form.username)
    return TokenOut(access_token=create_token(db, user, "API sign-in"))


@router.get("/me", tags=["auth"])
def me(user: ApiUser) -> UserOut:
    """The signed-in user."""
    return user


# Boards


@router.get("/boards", tags=["boards"])
def list_boards(db: DbSession, user: ApiUser) -> list[BoardOut]:
    return crud.list_boards(db, user)


@router.post("/boards", status_code=status.HTTP_201_CREATED, tags=["boards"])
def create_board(
    data: BoardIn, db: DbSession, user: ApiUser, with_lanes: bool = True
) -> BoardDetailOut:
    """Create a board. It starts with To do, In progress and Done lanes
    unless `with_lanes=false`."""
    return crud.create_board(db, user, data, with_lanes=with_lanes)


@router.get("/boards/{board_id}", tags=["boards"], responses=_NOT_FOUND)
def get_board(board_id: int, db: DbSession, user: ApiUser) -> BoardDetailOut:
    return _board_or_404(db, user, board_id)


@router.patch("/boards/{board_id}", tags=["boards"], responses=_NOT_FOUND)
def update_board(
    board_id: int, data: BoardUpdate, db: DbSession, user: ApiUser
) -> BoardDetailOut:
    return crud.update_board(db, _board_or_404(db, user, board_id), data)


@router.put("/boards/{board_id}", tags=["boards"], responses=_NOT_FOUND)
def replace_board(
    board_id: int, data: BoardIn, db: DbSession, user: ApiUser
) -> BoardDetailOut:
    """Replace the name and the description; a missing description
    becomes empty."""
    full = BoardUpdate(**data.model_dump())
    return crud.update_board(db, _board_or_404(db, user, board_id), full)


@router.delete(
    "/boards/{board_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["boards"],
    responses=_NOT_FOUND,
)
def delete_board(board_id: int, db: DbSession, user: ApiUser) -> Response:
    """Delete a board with all its lanes and tasks."""
    crud.delete_board(db, _board_or_404(db, user, board_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Lanes


@router.get("/boards/{board_id}/lanes", tags=["lanes"], responses=_NOT_FOUND)
def list_lanes(board_id: int, db: DbSession, user: ApiUser) -> list[LaneOut]:
    return _board_or_404(db, user, board_id).lanes


@router.post(
    "/boards/{board_id}/lanes",
    status_code=status.HTTP_201_CREATED,
    tags=["lanes"],
    responses=_NOT_FOUND,
)
def create_lane(
    board_id: int, data: LaneIn, db: DbSession, user: ApiUser
) -> LaneOut:
    """Add a lane at the right end of the board."""
    return crud.create_lane(db, _board_or_404(db, user, board_id), data)


@router.get("/lanes/{lane_id}", tags=["lanes"], responses=_NOT_FOUND)
def get_lane(lane_id: int, db: DbSession, user: ApiUser) -> LaneOut:
    return _lane_or_404(db, user, lane_id)


@router.patch("/lanes/{lane_id}", tags=["lanes"], responses=_NOT_FOUND)
def update_lane(
    lane_id: int, data: LaneUpdate, db: DbSession, user: ApiUser
) -> LaneOut:
    return crud.update_lane(db, _lane_or_404(db, user, lane_id), data)


@router.delete(
    "/lanes/{lane_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["lanes"],
    responses=_NOT_FOUND,
)
def delete_lane(lane_id: int, db: DbSession, user: ApiUser) -> Response:
    """Delete a lane with all its tasks."""
    crud.delete_lane(db, _lane_or_404(db, user, lane_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Tasks


@router.get("/boards/{board_id}/tasks", tags=["tasks"], responses=_NOT_FOUND)
def list_tasks(
    board_id: int,
    db: DbSession,
    user: ApiUser,
    q: str = "",
    priority: Priority | None = None,
) -> list[TaskOut]:
    """Tasks of a board; `q` searches titles and descriptions."""
    board = _board_or_404(db, user, board_id)
    return crud.list_tasks(db, board, text=q.strip(), priority=priority)


@router.post(
    "/tasks",
    status_code=status.HTTP_201_CREATED,
    tags=["tasks"],
    responses={422: {"description": "Invalid data or unknown lane"}},
)
def create_task(data: TaskIn, db: DbSession, user: ApiUser) -> TaskOut:
    _lane_for_task(db, user, data.lane_id)
    return crud.create_task(db, data)


@router.get("/tasks/due", tags=["tasks"])
def due_tasks(
    db: DbSession,
    user: ApiUser,
    within_days: Annotated[int, Query(ge=0, le=365)] = 1,
) -> list[DueTaskOut]:
    """Open tasks of all your boards that are overdue or due within
    `within_days` days (1 means today and tomorrow), most urgent first.
    Each task says its board, its lane and `days_left` (negative when
    overdue)."""
    return crud.due_soon(db, user, date.today(), within_days)


@router.get("/tasks/{task_id}/history", tags=["tasks"], responses=_NOT_FOUND)
def task_history(
    task_id: int, db: DbSession, user: ApiUser
) -> list[TaskEventOut]:
    """What happened to a task, oldest first: created, moved, edited,
    finished or reopened."""
    return _task_or_404(db, user, task_id).events


@router.get("/tasks/{task_id}", tags=["tasks"], responses=_NOT_FOUND)
def get_task(task_id: int, db: DbSession, user: ApiUser) -> TaskOut:
    return _task_or_404(db, user, task_id)


@router.patch("/tasks/{task_id}", tags=["tasks"], responses=_NOT_FOUND)
def update_task(
    task_id: int, data: TaskUpdate, db: DbSession, user: ApiUser
) -> TaskOut:
    """Change some fields of a task. Setting `lane_id` moves it to another
    lane of the same board."""
    task = _task_or_404(db, user, task_id)
    if data.lane_id is not None:
        _check_same_board(db, user, task, data.lane_id)
    return crud.update_task(db, task, data)


@router.put("/tasks/{task_id}", tags=["tasks"], responses=_NOT_FOUND)
def replace_task(
    task_id: int, data: TaskIn, db: DbSession, user: ApiUser
) -> TaskOut:
    """Replace every field of a task; fields left out get their defaults."""
    task = _task_or_404(db, user, task_id)
    _check_same_board(db, user, task, data.lane_id)
    return crud.update_task(db, task, TaskUpdate(**data.model_dump()))


def _check_same_board(
    db: Session, user: User, task: Task, lane_id: int
) -> None:
    """A task may move only to a lane of its own board: otherwise 422."""
    lane = _lane_for_task(db, user, lane_id)
    if lane.board_id != task.board_id:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Lane {lane.id} belongs to another board",
        )


@router.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["tasks"],
    responses=_NOT_FOUND,
)
def delete_task(task_id: int, db: DbSession, user: ApiUser) -> Response:
    crud.delete_task(db, _task_or_404(db, user, task_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Route names get an "api_" prefix, so url_path_for("create_board") on a
# page never builds an API address by mistake.
for _route in router.routes:
    _route.name = f"api_{_route.name}"
