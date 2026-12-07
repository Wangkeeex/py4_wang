"""Database operations for tasks."""

from collections.abc import Iterable
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Status, Task


def list_tasks(db: Session) -> list[Task]:
    return list(db.scalars(select(Task)))


def count_tasks(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Task)) or 0


def _board_order(task: Task) -> tuple:
    """Higher priority first, then the nearest due date, then the oldest."""
    return (-task.priority.rank, task.due_date or date.max, task.id)


def group_by_status(tasks: Iterable[Task]) -> dict[Status, list[Task]]:
    columns: dict[Status, list[Task]] = {status: [] for status in Status}
    for task in sorted(tasks, key=_board_order):
        columns[task.status].append(task)
    return columns
