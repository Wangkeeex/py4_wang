"""Database operations for tasks."""

from collections.abc import Iterable
from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Priority, Status, Task
from app.schemas import TaskIn


def list_tasks(
    db: Session, text: str = "", priority: Priority | None = None
) -> list[Task]:
    """Tasks whose title or description contains `text`, any letter case."""
    query = select(Task)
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


def count_tasks(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Task)) or 0


def count_by_status(db: Session) -> dict[Status, int]:
    counts = {status: 0 for status in Status}
    rows = db.execute(select(Task.status, func.count()).group_by(Task.status))
    counts.update({status: number for status, number in rows})
    return counts


def board_stats(db: Session, today: date) -> dict:
    """Numbers for the summary above the board."""
    counts = count_by_status(db)
    total = sum(counts.values())
    done = counts[Status.DONE]
    not_done = Task.status != Status.DONE
    overdue = db.scalar(
        select(func.count())
        .select_from(Task)
        .where(not_done, Task.due_date < today)
    )
    due_today = db.scalar(
        select(func.count())
        .select_from(Task)
        .where(not_done, Task.due_date == today)
    )
    return {
        "by_status": counts,
        "total": total,
        "done": done,
        "open": total - done,
        "overdue": overdue or 0,
        "due_today": due_today or 0,
        "percent": round(done * 100 / total) if total else 0,
    }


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
