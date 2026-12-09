"""Pydantic models used by the public API."""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Category(str, Enum):
    CLOUD = "Cloud"
    DATA_ENGINEERING = "Data Engineering"
    AI = "AI"
    OTHER = "Other"


class MessageCreate(BaseModel):
    """Fields students may provide while publishing a message."""

    model_config = ConfigDict(str_strip_whitespace=True)

    student_name: str = Field(min_length=1, max_length=80)
    message: str = Field(min_length=1, max_length=300)
    category: Category
    rating: int = Field(ge=1, le=5)

    @field_validator("student_name", "message")
    @classmethod
    def field_cannot_be_blank(cls, value: str) -> str:
        if not value:
            raise ValueError("Este campo no puede estar vacío.")
        return value


class MessageUpdate(BaseModel):
    """Only supplied fields are updated; timestamps are controlled by the server."""

    model_config = ConfigDict(str_strip_whitespace=True)

    student_name: str | None = Field(default=None, min_length=1, max_length=80)
    message: str | None = Field(default=None, min_length=1, max_length=300)
    category: Category | None = None
    rating: int | None = Field(default=None, ge=1, le=5)

    @field_validator("student_name", "message")
    @classmethod
    def optional_field_cannot_be_blank(cls, value: str | None) -> str | None:
        if value == "":
            raise ValueError("Este campo no puede estar vacío.")
        return value

    @model_validator(mode="after")
    def at_least_one_field_is_present(self) -> "MessageUpdate":
        if not self.model_fields_set:
            raise ValueError("Incluye al menos un campo que se pueda actualizar.")
        null_fields = [field for field in self.model_fields_set if getattr(self, field) is None]
        if null_fields:
            raise ValueError("Los campos que se actualizan no pueden ser null.")
        return self


class MessageResponse(BaseModel):
    """Public representation of one Firestore document."""

    id: str
    student_name: str
    message: str
    category: Category
    rating: int
    created_at: str | None
    updated_at: str | None


class MessageListResponse(BaseModel):
    messages: list[MessageResponse]
    count: int
