"""Database operations for users, boards, lanes and tasks.

Every lookup of a board, lane or task takes the signed-in user and finds
only that user's records: another user's record is "not found".
"""

from collections.abc import Iterable
from datetime import date, timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.models import (
    DEFAULT_LANES,
    DEMO_OWNER_USERNAME,
    ApiToken,
    Board,
    EventKind,
    Lane,
    Priority,
    Task,
    TaskEvent,
    User,
)
from app.schemas import (
    BoardIn,
    BoardUpdate,
    LaneIn,
    LaneUpdate,
    TaskIn,
    TaskUpdate,
)
from app.seed import copy_demo_boards

# Users


def create_user(
    db: Session, username: str, password: str, *, with_demo: bool = False
) -> User:
    user = User(username=username, password_hash=hash_password(password))
    db.add(user)
    if with_demo:
        copy_demo_boards(db, user)
    db.commit()
    return user


def change_password(db: Session, user: User, password: str) -> None:
    user.password_hash = hash_password(password)
    db.commit()


def delete_user(db: Session, user: User) -> None:
    """Delete a user with all their boards, lanes, tasks and tokens."""
    db.delete(user)
    db.commit()


def delete_token(db: Session, user: User, token_id: int) -> bool:
    token = db.get(ApiToken, token_id)
    if token is None or token.user_id != user.id:
        return False
    db.delete(token)
    db.commit()
    return True


# Boards


def list_boards(db: Session, user: User) -> list[Board]:
    return list(
        db.scalars(
            select(Board).where(Board.owner_id == user.id).order_by(Board.id)
        )
    )


def count_boards(db: Session) -> int:
    query = (
        select(func.count())
        .select_from(Board)
        .join(Board.owner)
        .where(User.username != DEMO_OWNER_USERNAME)
    )
    return db.scalar(query) or 0


def get_board(db: Session, user: User, board_id: int) -> Board | None:
    board = db.get(Board, board_id)
    return board if board is not None and board.owner_id == user.id else None


def create_board(
    db: Session, user: User, data: BoardIn, with_lanes: bool = True
) -> Board:
    """Create a board; by default it starts with To do, In progress, Done."""
    board = Board(**data.model_dump(), owner=user)
    if with_lanes:
        board.lanes = [
            Lane(name=name, position=index, is_done=is_done)
            for index, (name, is_done) in enumerate(DEFAULT_LANES)
        ]
    db.add(board)
    db.commit()
    return board


def update_board(db: Session, board: Board, data: BoardUpdate | BoardIn):
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(board, field, value)
    db.commit()
    return board


def delete_board(db: Session, board: Board) -> None:
    """Delete a board together with its lanes and their tasks."""
    db.delete(board)
    db.commit()


# Lanes


def get_lane(db: Session, user: User, lane_id: int) -> Lane | None:
    lane = db.get(Lane, lane_id)
    if lane is None or lane.board.owner_id != user.id:
        return None
    return lane


def _renumber(lanes: list[Lane]) -> None:
    for index, lane in enumerate(lanes):
        lane.position = index


def create_lane(db: Session, board: Board, data: LaneIn) -> Lane:
    """Add a lane at the right end of the board."""
    lane = Lane(**data.model_dump(), position=len(board.lanes))
    board.lanes.append(lane)
    db.commit()
    return lane


def update_lane(db: Session, lane: Lane, data: LaneUpdate | LaneIn) -> Lane:
    values = data.model_dump(exclude_unset=True)
    position = values.pop("position", None)
    for field, value in values.items():
        setattr(lane, field, value)
    if position is not None:
        lanes = [other for other in lane.board.lanes if other is not lane]
        lanes.insert(min(position, len(lanes)), lane)
        _renumber(lanes)
    db.commit()
    db.refresh(lane.board)
    return lane


def delete_lane(db: Session, lane: Lane) -> None:
    """Delete a lane together with its tasks."""
    board = lane.board
    db.delete(lane)
    db.flush()
    db.refresh(board)
    _renumber(board.lanes)
    db.commit()


# Tasks


def list_tasks(
    db: Session,
    board: Board,
    text: str = "",
    priority: Priority | None = None,
) -> list[Task]:
    """Tasks of a board; `text` is looked for in titles and descriptions."""
    query = select(Task).join(Lane).where(Lane.board_id == board.id)
    if text:
        query = query.where(
            or_(
                Task.title.icontains(text, autoescape=True),
                Task.description.icontains(text, autoescape=True),
            )
        )
    if priority is not None:
        query = query.where(Task.priority == priority)
    return list(db.scalars(query))


def count_tasks(db: Session, board: Board) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(Task)
            .join(Lane)
            .where(Lane.board_id == board.id)
        )
        or 0
    )


def due_soon(
    db: Session, user: User, today: date, within_days: int = 1
) -> list[Task]:
    """Open tasks of all the user's boards that are overdue or due within
    `within_days` days, the most urgent first."""
    query = (
        select(Task)
        .join(Lane)
        .join(Board)
        .where(
            Board.owner_id == user.id,
            Lane.is_done.is_(False),
            Task.due_date <= today + timedelta(days=within_days),
        )
        .order_by(Task.due_date, Task.id)
    )
    tasks = list(db.scalars(query))
    return sorted(tasks, key=lambda task: (task.due_date, -task.priority.rank))


def group_due(tasks: list[Task], today: date) -> dict[str, list[Task]]:
    """Split due tasks into overdue, due today and coming up."""
    groups: dict[str, list[Task]] = {"overdue": [], "today": [], "soon": []}
    for task in tasks:
        if task.due_date < today:
            groups["overdue"].append(task)
        elif task.due_date == today:
            groups["today"].append(task)
        else:
            groups["soon"].append(task)
    return groups


def done_lane(board: Board) -> Lane | None:
    """The lane where finished tasks go: the first lane marked done."""
    return next((lane for lane in board.lanes if lane.is_done), None)


def postpone_task(db: Session, task: Task, due: date) -> Task:
    if task.due_date != due:
        task.due_date = due
        _record(task, EventKind.EDITED, f"Due date moved to {due:%d %b %Y}")
    db.commit()
    return task


def board_stats(db: Session, board: Board, today: date) -> dict:
    """Numbers for the summary of a board."""
    tasks = list_tasks(db, board)
    open_tasks = [task for task in tasks if not task.is_done]
    return {
        "total": len(tasks),
        "done": len(tasks) - len(open_tasks),
        "overdue": sum(task.is_overdue(today) for task in open_tasks),
        "due_today": sum(task.due_date == today for task in open_tasks),
        "lanes": len(board.lanes),
    }


def get_task(db: Session, user: User, task_id: int) -> Task | None:
    task = db.get(Task, task_id)
    if task is None or task.lane.board.owner_id != user.id:
        return None
    return task


_FIELD_NAMES = {
    "title": "title",
    "description": "description",
    "priority": "priority",
    "due_date": "due date",
}


def _record(task: Task, kind: EventKind, detail: str) -> None:
    task.events.append(TaskEvent(kind=kind, detail=detail))


def _record_move(task: Task, old: Lane, new: Lane) -> None:
    """Log a move; reaching or leaving a done lane is said as such."""
    if new.is_done and not old.is_done:
        _record(task, EventKind.COMPLETED, f"Finished: moved to {new.name}")
    elif old.is_done and not new.is_done:
        _record(task, EventKind.REOPENED, f"Reopened: moved to {new.name}")
    else:
        _record(task, EventKind.MOVED, f"Moved from {old.name} to {new.name}")


def create_task(db: Session, data: TaskIn) -> Task:
    task = Task(**data.model_dump())
    db.add(task)
    db.flush()
    db.refresh(task)
    _record(task, EventKind.CREATED, f"Added to {task.lane.name}")
    db.commit()
    db.refresh(task)
    return task


def update_task(db: Session, task: Task, data: TaskIn | TaskUpdate) -> Task:
    """Change a task and log what changed; nothing changed logs nothing."""
    old_lane = task.lane
    changed = []
    for field, value in data.model_dump(exclude_unset=True).items():
        if getattr(task, field) == value:
            continue
        setattr(task, field, value)
        if field in _FIELD_NAMES:
            changed.append(_FIELD_NAMES[field])
    if changed:
        _record(task, EventKind.EDITED, "Changed " + ", ".join(changed))
    db.flush()
    db.refresh(task)
    if task.lane is not old_lane:
        _record_move(task, old_lane, task.lane)
    db.commit()
    db.refresh(task)
    return task


def move_task(db: Session, task: Task, lane: Lane) -> Task:
    if lane is not task.lane:
        _record_move(task, task.lane, lane)
        task.lane = lane
    db.commit()
    return task


def delete_task(db: Session, task: Task) -> None:
    db.delete(task)
    db.commit()


def _board_order(task: Task) -> tuple:
    """Higher priority first, then the nearest due date, then the oldest."""
    return (-task.priority.rank, task.due_date or date.max, task.id)


def group_by_lane(
    board: Board, tasks: Iterable[Task]
) -> list[tuple[Lane, list[Task]]]:
    columns: dict[int, list[Task]] = {lane.id: [] for lane in board.lanes}
    for task in sorted(tasks, key=_board_order):
        columns[task.lane_id].append(task)
    return [(lane, columns[lane.id]) for lane in board.lanes]
