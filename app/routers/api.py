"""JSON API under /api: the same boards, lanes and tasks as the pages."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app import crud
from app.db import get_db
from app.models import Board, Lane, Priority, Task
from app.schemas import (
    BoardDetailOut,
    BoardIn,
    BoardOut,
    BoardUpdate,
    HealthOut,
    LaneIn,
    LaneOut,
    LaneUpdate,
    TaskIn,
    TaskOut,
    TaskUpdate,
)

router = APIRouter(prefix="/api")

DbSession = Annotated[Session, Depends(get_db)]

_NOT_FOUND = {status.HTTP_404_NOT_FOUND: {"description": "Not found"}}


def _board_or_404(db: Session, board_id: int) -> Board:
    board = crud.get_board(db, board_id)
    if board is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Board not found")
    return board


def _lane_or_404(db: Session, lane_id: int) -> Lane:
    lane = crud.get_lane(db, lane_id)
    if lane is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Lane not found")
    return lane


def _task_or_404(db: Session, task_id: int) -> Task:
    task = crud.get_task(db, task_id)
    if task is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found")
    return task


def _lane_for_task(db: Session, lane_id: int) -> Lane:
    """A lane named in a request body must exist: otherwise 422."""
    lane = crud.get_lane(db, lane_id)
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


# Boards


@router.get("/boards", tags=["boards"])
def list_boards(db: DbSession) -> list[BoardOut]:
    return crud.list_boards(db)


@router.post("/boards", status_code=status.HTTP_201_CREATED, tags=["boards"])
def create_board(
    data: BoardIn, db: DbSession, with_lanes: bool = True
) -> BoardDetailOut:
    """Create a board. It starts with To do, In progress and Done lanes
    unless `with_lanes=false`."""
    return crud.create_board(db, data, with_lanes=with_lanes)


@router.get("/boards/{board_id}", tags=["boards"], responses=_NOT_FOUND)
def get_board(board_id: int, db: DbSession) -> BoardDetailOut:
    return _board_or_404(db, board_id)


@router.patch("/boards/{board_id}", tags=["boards"], responses=_NOT_FOUND)
def update_board(
    board_id: int, data: BoardUpdate, db: DbSession
) -> BoardDetailOut:
    return crud.update_board(db, _board_or_404(db, board_id), data)


@router.put("/boards/{board_id}", tags=["boards"], responses=_NOT_FOUND)
def replace_board(
    board_id: int, data: BoardIn, db: DbSession
) -> BoardDetailOut:
    """Replace the name and the description; a missing description
    becomes empty."""
    full = BoardUpdate(**data.model_dump())
    return crud.update_board(db, _board_or_404(db, board_id), full)


@router.delete(
    "/boards/{board_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["boards"],
    responses=_NOT_FOUND,
)
def delete_board(board_id: int, db: DbSession) -> Response:
    """Delete a board with all its lanes and tasks."""
    crud.delete_board(db, _board_or_404(db, board_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Lanes


@router.get("/boards/{board_id}/lanes", tags=["lanes"], responses=_NOT_FOUND)
def list_lanes(board_id: int, db: DbSession) -> list[LaneOut]:
    return _board_or_404(db, board_id).lanes


@router.post(
    "/boards/{board_id}/lanes",
    status_code=status.HTTP_201_CREATED,
    tags=["lanes"],
    responses=_NOT_FOUND,
)
def create_lane(board_id: int, data: LaneIn, db: DbSession) -> LaneOut:
    """Add a lane at the right end of the board."""
    return crud.create_lane(db, _board_or_404(db, board_id), data)


@router.get("/lanes/{lane_id}", tags=["lanes"], responses=_NOT_FOUND)
def get_lane(lane_id: int, db: DbSession) -> LaneOut:
    return _lane_or_404(db, lane_id)


@router.patch("/lanes/{lane_id}", tags=["lanes"], responses=_NOT_FOUND)
def update_lane(lane_id: int, data: LaneUpdate, db: DbSession) -> LaneOut:
    return crud.update_lane(db, _lane_or_404(db, lane_id), data)


@router.delete(
    "/lanes/{lane_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["lanes"],
    responses=_NOT_FOUND,
)
def delete_lane(lane_id: int, db: DbSession) -> Response:
    """Delete a lane with all its tasks."""
    crud.delete_lane(db, _lane_or_404(db, lane_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Tasks


@router.get("/boards/{board_id}/tasks", tags=["tasks"], responses=_NOT_FOUND)
def list_tasks(
    board_id: int,
    db: DbSession,
    q: str = "",
    priority: Priority | None = None,
) -> list[TaskOut]:
    """Tasks of a board; `q` searches titles and descriptions."""
    board = _board_or_404(db, board_id)
    return crud.list_tasks(db, board, text=q.strip(), priority=priority)


@router.post(
    "/tasks",
    status_code=status.HTTP_201_CREATED,
    tags=["tasks"],
    responses={422: {"description": "Invalid data or unknown lane"}},
)
def create_task(data: TaskIn, db: DbSession) -> TaskOut:
    _lane_for_task(db, data.lane_id)
    return crud.create_task(db, data)


@router.get("/tasks/{task_id}", tags=["tasks"], responses=_NOT_FOUND)
def get_task(task_id: int, db: DbSession) -> TaskOut:
    return _task_or_404(db, task_id)


@router.patch("/tasks/{task_id}", tags=["tasks"], responses=_NOT_FOUND)
def update_task(task_id: int, data: TaskUpdate, db: DbSession) -> TaskOut:
    """Change some fields of a task. Setting `lane_id` moves it to another
    lane of the same board."""
    task = _task_or_404(db, task_id)
    if data.lane_id is not None:
        _check_same_board(db, task, data.lane_id)
    return crud.update_task(db, task, data)


@router.put("/tasks/{task_id}", tags=["tasks"], responses=_NOT_FOUND)
def replace_task(task_id: int, data: TaskIn, db: DbSession) -> TaskOut:
    """Replace every field of a task; fields left out get their defaults."""
    task = _task_or_404(db, task_id)
    _check_same_board(db, task, data.lane_id)
    return crud.update_task(db, task, TaskUpdate(**data.model_dump()))


def _check_same_board(db: Session, task: Task, lane_id: int) -> None:
    """A task may move only to a lane of its own board: otherwise 422."""
    lane = _lane_for_task(db, lane_id)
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
def delete_task(task_id: int, db: DbSession) -> Response:
    crud.delete_task(db, _task_or_404(db, task_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
