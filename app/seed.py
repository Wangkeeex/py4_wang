"""Demo boards a new user can start with."""

from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models import (
    Board,
    EventKind,
    Lane,
    Priority,
    Task,
    TaskEvent,
    User,
)

# Each board: name, description, lanes (name, is done), and tasks
# (title, description, lane number, priority, due date in days from today).
_DEMO_BOARDS = [
    (
        "Lab 4 · Kanban board",
        "Building this web service for the course.",
        [("To do", False), ("In progress", False), ("Done", True)],
        [
            (
                "Write the README",
                "Commands to create the virtual environment, install the "
                "packages and start the app.",
                0,
                Priority.HIGH,
                2,
            ),
            (
                "Prepare a short demo",
                "Show adding, editing, moving and deleting a task in two "
                "minutes.",
                0,
                Priority.MEDIUM,
                6,
            ),
            (
                "Read about HTTP status codes",
                "When to answer 200, 201, 204, 404 and 422.",
                0,
                Priority.LOW,
                None,
            ),
            (
                "Design the database tables",
                "Boards, lanes and tasks, linked one to many.",
                1,
                Priority.HIGH,
                -1,
            ),
            (
                "Style the board page",
                "Columns, cards, priority colours and a dark theme.",
                1,
                Priority.MEDIUM,
                0,
            ),
            (
                "Create the FastAPI skeleton",
                "Application module, templates folder and static files.",
                2,
                Priority.MEDIUM,
                -2,
            ),
            (
                "Set up the virtual environment",
                "Create .venv and install the packages from requirements.txt.",
                2,
                Priority.LOW,
                -4,
            ),
        ],
    ),
    (
        "Exam session",
        "Winter exams, one note per subject.",
        [("To revise", False), ("Revising", False), ("Passed", True)],
        [
            (
                "Machine learning",
                "Go through the lecture notes and solve two old papers.",
                0,
                Priority.HIGH,
                9,
            ),
            (
                "Distributed systems",
                "Consensus, replication and the CAP theorem.",
                1,
                Priority.MEDIUM,
                5,
            ),
            (
                "Academic English",
                "Essay handed in, oral part passed.",
                2,
                Priority.LOW,
                -3,
            ),
        ],
    ),
]


def seed_demo_boards(db: Session, user: User) -> int:
    """Give a new user the demo boards; return how many were added."""
    today = date.today()
    for name, description, lane_specs, task_specs in _DEMO_BOARDS:
        lanes = [
            Lane(name=lane_name, position=index, is_done=is_done)
            for index, (lane_name, is_done) in enumerate(lane_specs)
        ]
        for title, text, lane_index, priority, days in task_specs:
            due = None if days is None else today + timedelta(days=days)
            lane = lanes[lane_index]
            task = Task(
                title=title, description=text, priority=priority, due_date=due
            )
            task.events.append(
                TaskEvent(
                    kind=EventKind.CREATED,
                    detail=f"Added to {lane.name} (example data)",
                )
            )
            lane.tasks.append(task)
        db.add(
            Board(name=name, description=description, lanes=lanes, owner=user)
        )
    db.commit()
    return len(_DEMO_BOARDS)
