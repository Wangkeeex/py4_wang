"""Initialize the shared demo templates and copy them to new accounts."""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    DEMO_OWNER_USERNAME,
    Board,
    EventKind,
    Lane,
    Priority,
    Task,
    TaskEvent,
    User,
    utcnow,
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


def _demo_owner(db: Session) -> User | None:
    return db.scalar(select(User).where(User.username == DEMO_OWNER_USERNAME))


def _add_example_task(lane: Lane, task: Task) -> None:
    task.events.append(
        TaskEvent(
            kind=EventKind.CREATED,
            detail=f"Added to {lane.name} (example data)",
        )
    )
    lane.tasks.append(task)


def initialize_demo_boards(db: Session) -> None:
    """Create the system owner's boards once in the startup transaction."""
    if _demo_owner(db) is not None:
        return

    owner = User(
        username=DEMO_OWNER_USERNAME, password_hash="!", created_at=utcnow()
    )
    template_date = owner.created_at.date()
    for name, description, lane_specs, task_specs in _DEMO_BOARDS:
        lanes = [
            Lane(name=lane_name, position=index, is_done=is_done)
            for index, (lane_name, is_done) in enumerate(lane_specs)
        ]
        for title, text, lane_index, priority, days in task_specs:
            due = (
                None if days is None else template_date + timedelta(days=days)
            )
            _add_example_task(
                lanes[lane_index],
                Task(
                    title=title,
                    description=text,
                    priority=priority,
                    due_date=due,
                ),
            )
        db.add(
            Board(name=name, description=description, lanes=lanes, owner=owner)
        )


def copy_demo_boards(db: Session, user: User) -> None:
    """Copy the stored templates and shift deadlines to the signup date."""
    owner = _demo_owner(db)
    if owner is None:
        raise RuntimeError("The demo boards have not been initialized")

    date_shift = date.today() - owner.created_at.date()
    for source_board in owner.boards:
        board = Board(
            name=source_board.name,
            description=source_board.description,
            owner=user,
        )
        for source_lane in source_board.lanes:
            lane = Lane(
                name=source_lane.name,
                position=source_lane.position,
                is_done=source_lane.is_done,
            )
            for source_task in source_lane.tasks:
                due = source_task.due_date
                if due is not None:
                    due += date_shift
                _add_example_task(
                    lane,
                    Task(
                        title=source_task.title,
                        description=source_task.description,
                        priority=source_task.priority,
                        due_date=due,
                    ),
                )
            board.lanes.append(lane)
        db.add(board)
