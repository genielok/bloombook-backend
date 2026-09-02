from datetime import time
from typing import Self

from pydantic import ConfigDict, Field, model_validator

from app.schemas.common import CamelModel, Category


class BusinessHourCreate(CamelModel):
    # 0=Monday ... 6=Sunday，与 Python date.weekday() 保持一致
    day_of_week: int = Field(ge=0, le=6)
    is_open: bool
    start_time: time | None = None
    end_time: time | None = None

    @model_validator(mode="after")
    def validate_opening_times(self) -> Self:
        if not self.is_open:
            return self

        if self.start_time is None or self.end_time is None:
            raise ValueError("Open days require startTime and endTime")
        if self.start_time >= self.end_time:
            raise ValueError("startTime must be earlier than endTime")
        return self


class StudioBase(CamelModel):
    name: str
    rating: str = "0.0"
    review_num: int = 0
    category: Category
    city: str
    address: str
    service_tags: list[str] = Field(default_factory=list)
    img_url: str
    description: str
    phone: str
    email: str
    capacity: int = Field(default=1, ge=1, le=20)
    slot_interval_minutes: int = Field(default=30, ge=5, le=240)
    business_hours: list[BusinessHourCreate] = Field(default_factory=list)

    model_config = ConfigDict(use_enum_values=True)


class StudioCreate(CamelModel):
    name: str = Field(min_length=1, max_length=120)
    category: Category
    city: str = Field(min_length=1, max_length=80)
    address: str = Field(min_length=1, max_length=255)
    img_url: str = Field(default="", max_length=500)
    description: str = ""
    phone: str = Field(default="", max_length=30)
    email: str = Field(default="", max_length=255)
    capacity: int = Field(default=1, ge=1, le=20)
    slot_interval_minutes: int = Field(default=30, ge=5, le=240)
    business_hours: list[BusinessHourCreate] = Field(min_length=7, max_length=7)

    model_config = ConfigDict(use_enum_values=True)

    @model_validator(mode="after")
    def validate_business_hours(self) -> Self:
        days = {item.day_of_week for item in self.business_hours}
        if days != set(range(7)):
            raise ValueError(
                "businessHours must contain each dayOfWeek from 0 to 6 once"
            )
        return self


class BookingSettingsUpdate(CamelModel):
    capacity: int = Field(ge=1, le=20)
    slot_interval_minutes: int = Field(ge=5, le=240)


class StudioOut(StudioBase):
    id: str


class ServiceOut(CamelModel):
    id: str
    name: str
    service_category: str
    price: float
    duration_minutes: int
    description: str
    active: bool


class StudioDetailsOut(StudioOut):
    service_items: list[ServiceOut] = Field(default_factory=list)


class StudioSearchRequest(CamelModel):
    search_text: str | None = None
    location: str | None = None
    category: Category | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    model_config = ConfigDict(use_enum_values=True)
