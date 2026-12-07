"""Database tables."""

from datetime import date, datetime, timezone
from enum import StrEnum

from sqlalchemy import Date, DateTime, Engine, Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

TITLE_MAX_LENGTH = 120
DESCRIPTION_MAX_LENGTH = 2000


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Status(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"

    @property
    def label(self) -> str:
        return STATUS_LABELS[self]

    @property
    def previous(self) -> "Status | None":
        columns = list(Status)
        index = columns.index(self)
        return columns[index - 1] if index > 0 else None

    @property
    def next(self) -> "Status | None":
        columns = list(Status)
        index = columns.index(self)
        return columns[index + 1] if index + 1 < len(columns) else None


STATUS_LABELS = {
    Status.TODO: "To do",
    Status.IN_PROGRESS: "In progress",
    Status.DONE: "Done",
}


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


def _stored_as_value(enum_class: type[StrEnum]) -> Enum:
    """Store the enum value ("in_progress"), not the member name."""
    return Enum(
        enum_class,
        native_enum=False,
        length=20,
        values_callable=lambda members: [member.value for member in members],
    )


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[Status] = mapped_column(
        _stored_as_value(Status), default=Status.TODO, index=True
    )
    priority: Mapped[Priority] = mapped_column(
        _stored_as_value(Priority), default=Priority.MEDIUM
    )
    due_date: Mapped[date | None] = mapped_column(Date, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    @property
    def is_done(self) -> bool:
        return self.status == Status.DONE

    def is_overdue(self, today: date) -> bool:
        return (
            self.due_date is not None
            and self.due_date < today
            and not self.is_done
        )


def create_tables(engine: Engine) -> None:
    Base.metadata.create_all(bind=engine)
