"""Demo tasks added when the database is empty."""

from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.crud import count_tasks
from app.models import Priority, Status, Task

# Title, description, column, priority, due date in days from today.
_DEMO_TASKS = [
    (
        "Write the README",
        "Commands to create the virtual environment, install the packages "
        "and start the app.",
        Status.TODO,
        Priority.HIGH,
        2,
    ),
    (
        "Prepare a short demo",
        "Show adding, editing, moving and deleting a task in two minutes.",
        Status.TODO,
        Priority.MEDIUM,
        6,
    ),
    (
        "Read about HTTP status codes",
        "When to answer 200, 201, 204, 404 and 422.",
        Status.TODO,
        Priority.LOW,
        None,
    ),
    (
        "Design the database table",
        "Title, description, status, priority and due date.",
        Status.IN_PROGRESS,
        Priority.HIGH,
        -1,
    ),
    (
        "Style the board page",
        "Columns, cards, priority colours and a dark theme.",
        Status.IN_PROGRESS,
        Priority.MEDIUM,
        0,
    ),
    (
        "Create the FastAPI skeleton",
        "Application module, templates folder and static files.",
        Status.DONE,
        Priority.MEDIUM,
        -2,
    ),
    (
        "Set up the virtual environment",
        "Create .venv and install the packages from requirements.txt.",
        Status.DONE,
        Priority.LOW,
        -4,
    ),
]


def seed_demo_tasks(db: Session) -> int:
    """Add the demo tasks to an empty database; return how many were added."""
    if count_tasks(db):
        return 0
    today = date.today()
    tasks = [
        Task(
            title=title,
            description=description,
            status=status,
            priority=priority,
            due_date=None if days is None else today + timedelta(days=days),
        )
        for title, description, status, priority, days in _DEMO_TASKS
    ]
    db.add_all(tasks)
    db.commit()
    return len(tasks)
