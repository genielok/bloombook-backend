from enum import Enum
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    code: int = 0
    message: str = "success"
    data: T | None = None
    total: int = 0


class ListResponse(BaseModel, Generic[T]):
    code: int = 0
    message: str = "success"
    data: list[T] = Field(default_factory=list)
    total: int = 0


# Match frontend
class Category(str, Enum):
    hair = "hair"
    nails = "nails"
    massage = "massage"
    spa = "spa"
    barber = "barber"
    makeup = "makeup"
    tanning = "tanning"
    waxing = "waxing"


def to_camel(s: str) -> str:
    parts = s.split("_")
    return parts[0] + "".join(word.capitalize() for word in parts[1:])


class CamelModel(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
    )


class UploadResponse(CamelModel):
    url: str
