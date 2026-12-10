"""Validation of the data sent by forms and by the JSON API."""

from datetime import date, datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
)

from app.models import (
    BOARD_DESCRIPTION_MAX_LENGTH,
    BOARD_NAME_MAX_LENGTH,
    DESCRIPTION_MAX_LENGTH,
    LANE_NAME_MAX_LENGTH,
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    TITLE_MAX_LENGTH,
    USERNAME_MAX_LENGTH,
    USERNAME_MIN_LENGTH,
    EventKind,
    Priority,
)


def _blank_date_is_none(value: object) -> object:
    return None if value == "" else value


# Accounts


class UserIn(BaseModel):
    """A new account: letters, digits, dots, dashes and underscores."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"username": "student", "password": "a long pass"}]
        },
    )

    username: str = Field(
        min_length=USERNAME_MIN_LENGTH,
        max_length=USERNAME_MAX_LENGTH,
        pattern=r"^[A-Za-z0-9_.-]+$",
    )
    password: str = Field(
        min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH
    )

    _strip_name = field_validator("username", mode="before")(
        lambda value: value.strip() if isinstance(value, str) else value
    )


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Data a user sends. Fields left out of an update keep their old value;
# an update cannot set a required field to null.


class BoardIn(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "name": "Diploma project",
                    "description": "Chapters and experiments",
                }
            ]
        },
    )

    name: str = Field(min_length=1, max_length=BOARD_NAME_MAX_LENGTH)
    description: str = Field(
        default="", max_length=BOARD_DESCRIPTION_MAX_LENGTH
    )


class BoardUpdate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={"examples": [{"name": "Diploma project 2027"}]},
    )

    name: str = Field(
        default=None, min_length=1, max_length=BOARD_NAME_MAX_LENGTH
    )
    description: str = Field(
        default=None, max_length=BOARD_DESCRIPTION_MAX_LENGTH
    )


class LaneIn(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={"examples": [{"name": "Review", "is_done": False}]},
    )

    name: str = Field(min_length=1, max_length=LANE_NAME_MAX_LENGTH)
    is_done: bool = Field(
        default=False, description="Tasks in this lane count as finished."
    )


class LaneUpdate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [{"name": "Code review", "position": 1}]
        },
    )

    name: str = Field(
        default=None, min_length=1, max_length=LANE_NAME_MAX_LENGTH
    )
    is_done: bool = Field(default=None)
    position: int = Field(
        default=None, ge=0, description="New place in the board, from 0."
    )


class TaskIn(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "lane_id": 1,
                    "title": "Try the API",
                    "description": "Created from /docs",
                    "priority": "high",
                    "due_date": "2026-12-20",
                }
            ]
        },
    )

    lane_id: int = Field(description="The lane the task is in.")
    title: str = Field(min_length=1, max_length=TITLE_MAX_LENGTH)
    description: str = Field(default="", max_length=DESCRIPTION_MAX_LENGTH)
    priority: Priority = Priority.MEDIUM
    due_date: date | None = None

    _blank_date = field_validator("due_date", mode="before")(
        _blank_date_is_none
    )


class TaskUpdate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={"examples": [{"lane_id": 3, "priority": "low"}]},
    )

    lane_id: int = Field(
        default=None, description="Move the task to another lane."
    )
    title: str = Field(default=None, min_length=1, max_length=TITLE_MAX_LENGTH)
    description: str = Field(default=None, max_length=DESCRIPTION_MAX_LENGTH)
    priority: Priority = Field(default=None)
    due_date: date | None = None


# Data the API returns.


class LaneOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    board_id: int
    name: str
    position: int
    is_done: bool
    task_count: int


class BoardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    created_at: datetime
    task_count: int
    done_count: int


class BoardDetailOut(BoardOut):
    lanes: list[LaneOut]


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    board_id: int
    lane_id: int
    title: str
    description: str
    priority: Priority
    due_date: date | None
    is_done: bool
    created_at: datetime
    updated_at: datetime


# Messages for form fields.

_MESSAGES = {
    "missing": "This field is required.",
    "string_too_short": "This field is required.",
    "enum": "Choose one of the listed options.",
    "int_parsing": "Choose one of the listed options.",
    "date_from_datetime_parsing": "Enter a valid date.",
    "date_parsing": "Enter a valid date.",
    "date_type": "Enter a valid date.",
    "string_pattern_mismatch": (
        "Use only letters, digits, dots, dashes and underscores."
    ),
}


def error_messages(error: ValidationError) -> dict[str, str]:
    """Turn a validation error into one short message per form field."""
    messages: dict[str, str] = {}
    for item in error.errors():
        field = str(item["loc"][0]) if item["loc"] else "form"
        if item.get("input") == "":
            text = "This field is required."
        elif item["type"] == "string_too_long":
            text = f"Use at most {item['ctx']['max_length']} characters."
        elif (
            item["type"] == "string_too_short"
            and item["ctx"].get("min_length", 1) > 1
        ):
            text = f"Use at least {item['ctx']['min_length']} characters."
        else:
            text = _MESSAGES.get(item["type"], item["msg"])
        messages.setdefault(field, text)
    return messages


class TaskEventOut(BaseModel):
    """One entry in the history of a task."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: EventKind
    detail: str
    at: datetime


class DueTaskOut(TaskOut):
    """A task that needs attention, with where it is and how urgent."""

    board_name: str
    lane_name: str
    days_left: int = Field(
        description="Days until the due date; negative when overdue."
    )


class HealthOut(BaseModel):
    status: str
    boards: int
