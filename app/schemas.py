"""Validation of task data sent by forms."""

from datetime import date

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
)

from app.models import (
    DESCRIPTION_MAX_LENGTH,
    TITLE_MAX_LENGTH,
    Priority,
    Status,
)


class TaskIn(BaseModel):
    """Fields a user can set on a task."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=TITLE_MAX_LENGTH)
    description: str = Field(default="", max_length=DESCRIPTION_MAX_LENGTH)
    status: Status = Status.TODO
    priority: Priority = Priority.MEDIUM
    due_date: date | None = None

    @field_validator("due_date", mode="before")
    @classmethod
    def blank_date_means_none(cls, value: object) -> object:
        return None if value == "" else value


_MESSAGES = {
    "missing": "This field is required.",
    "string_too_short": "This field is required.",
    "enum": "Choose one of the listed options.",
    "date_from_datetime_parsing": "Enter a valid date.",
    "date_parsing": "Enter a valid date.",
    "date_type": "Enter a valid date.",
}


def error_messages(error: ValidationError) -> dict[str, str]:
    """Turn a validation error into one short message per form field."""
    messages: dict[str, str] = {}
    for item in error.errors():
        field = str(item["loc"][0]) if item["loc"] else "form"
        if item["type"] == "string_too_long":
            text = f"Use at most {item['ctx']['max_length']} characters."
        else:
            text = _MESSAGES.get(item["type"], item["msg"])
        messages.setdefault(field, text)
    return messages
