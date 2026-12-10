"""Database tables.

A user owns boards, a board has lanes, a lane has tasks, and a task has
history events. A user also has API tokens. Every link is one to many
and deletes cascade downwards.
"""

from datetime import UTC, date, datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    Connection,
    Date,
    DateTime,
    Engine,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

USERNAME_MIN_LENGTH = 3
USERNAME_MAX_LENGTH = 30
# The @ keeps this system username outside the registration rules.
DEMO_OWNER_USERNAME = "@demo"
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128
TOKEN_NAME_MAX_LENGTH = 40
BOARD_NAME_MAX_LENGTH = 80
BOARD_DESCRIPTION_MAX_LENGTH = 500
LANE_NAME_MAX_LENGTH = 40
TITLE_MAX_LENGTH = 120
DESCRIPTION_MAX_LENGTH = 2000

# Lanes every new board starts with: name and whether tasks there are done.
DEFAULT_LANES = [("To do", False), ("In progress", False), ("Done", True)]


def utcnow() -> datetime:
    return datetime.now(UTC)


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

    @property
    def label(self) -> str:
        return self.value.capitalize()

    @property
    def rank(self) -> int:
        return list(Priority).index(self)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(
        String(USERNAME_MAX_LENGTH), unique=True, index=True
    )
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    boards: Mapped[list["Board"]] = relationship(
        back_populates="owner",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Board.id",
    )
    tokens: Mapped[list["ApiToken"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ApiToken.id",
    )


class ApiToken(Base):
    """A personal token for the API. Only a hash of the token is stored."""

    __tablename__ = "api_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(TOKEN_NAME_MAX_LENGTH))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    hint: Mapped[str] = mapped_column(String(8))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )
    last_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )

    user: Mapped[User] = relationship(back_populates="tokens")


class Board(Base):
    __tablename__ = "boards"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(BOARD_NAME_MAX_LENGTH))
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    lanes: Mapped[list["Lane"]] = relationship(
        back_populates="board",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Lane.position, Lane.id",
    )
    owner: Mapped[User] = relationship(back_populates="boards")

    @property
    def task_count(self) -> int:
        return sum(lane.task_count for lane in self.lanes)

    @property
    def done_count(self) -> int:
        return sum(lane.task_count for lane in self.lanes if lane.is_done)


class Lane(Base):
    __tablename__ = "lanes"

    id: Mapped[int] = mapped_column(primary_key=True)
    board_id: Mapped[int] = mapped_column(
        ForeignKey("boards.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(LANE_NAME_MAX_LENGTH))
    position: Mapped[int] = mapped_column(Integer, default=0)
    is_done: Mapped[bool] = mapped_column(Boolean, default=False)

    board: Mapped[Board] = relationship(back_populates="lanes")
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="lane",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    @property
    def task_count(self) -> int:
        return len(self.tasks)

    def _neighbour(self, step: int) -> "Lane | None":
        lanes = self.board.lanes
        index = lanes.index(self) + step
        return lanes[index] if 0 <= index < len(lanes) else None

    @property
    def previous(self) -> "Lane | None":
        return self._neighbour(-1)

    @property
    def next(self) -> "Lane | None":
        return self._neighbour(1)


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    lane_id: Mapped[int] = mapped_column(
        ForeignKey("lanes.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    description: Mapped[str] = mapped_column(Text, default="")
    priority: Mapped[Priority] = mapped_column(
        Enum(
            Priority,
            native_enum=False,
            length=20,
            values_callable=lambda members: [m.value for m in members],
        ),
        default=Priority.MEDIUM,
    )
    due_date: Mapped[date | None] = mapped_column(Date, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    lane: Mapped[Lane] = relationship(back_populates="tasks")
    events: Mapped[list["TaskEvent"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="TaskEvent.id",
    )

    @property
    def board_id(self) -> int:
        return self.lane.board_id

    @property
    def board_name(self) -> str:
        return self.lane.board.name

    @property
    def lane_name(self) -> str:
        return self.lane.name

    @property
    def days_left(self) -> int | None:
        """Days until the due date; negative when it is overdue."""
        if self.due_date is None:
            return None
        return (self.due_date - date.today()).days

    @property
    def is_done(self) -> bool:
        return self.lane.is_done

    def is_overdue(self, today: date) -> bool:
        return (
            self.due_date is not None
            and self.due_date < today
            and not self.is_done
        )


class EventKind(StrEnum):
    CREATED = "created"
    MOVED = "moved"
    COMPLETED = "completed"
    REOPENED = "reopened"
    EDITED = "edited"


class TaskEvent(Base):
    """One entry in the history of a task: what happened and when."""

    __tablename__ = "task_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(
        ForeignKey("tasks.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[EventKind] = mapped_column(
        Enum(
            EventKind,
            native_enum=False,
            length=20,
            values_callable=lambda members: [m.value for m in members],
        )
    )
    detail: Mapped[str] = mapped_column(String(200))
    at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    task: Mapped[Task] = relationship(back_populates="events")


def create_tables(bind: Engine | Connection) -> None:
    Base.metadata.create_all(bind=bind)
