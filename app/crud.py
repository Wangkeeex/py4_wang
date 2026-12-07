"""Database operations for tasks."""

from collections.abc import Iterable
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Status, Task
from app.schemas import TaskIn


def list_tasks(db: Session) -> list[Task]:
    return list(db.scalars(select(Task)))


def count_tasks(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Task)) or 0


def get_task(db: Session, task_id: int) -> Task | None:
    return db.get(Task, task_id)


def create_task(db: Session, data: TaskIn) -> Task:
    task = Task(**data.model_dump())
    db.add(task)
    db.commit()
    return task


def update_task(db: Session, task: Task, data: TaskIn) -> Task:
    for field, value in data.model_dump().items():
        setattr(task, field, value)
    db.commit()
    return task


def move_task(db: Session, task: Task, status: Status) -> Task:
    task.status = status
    db.commit()
    return task


def delete_task(db: Session, task: Task) -> None:
    db.delete(task)
    db.commit()


def _board_order(task: Task) -> tuple:
    """Higher priority first, then the nearest due date, then the oldest."""
    return (-task.priority.rank, task.due_date or date.max, task.id)


def group_by_status(tasks: Iterable[Task]) -> dict[Status, list[Task]]:
    columns: dict[Status, list[Task]] = {status: [] for status in Status}
    for task in sorted(tasks, key=_board_order):
        columns[task.status].append(task)
    return columns
