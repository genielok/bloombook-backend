from datetime import date, datetime, time
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import Field, model_validator

from app.schemas.common import CamelModel
from app.schemas.staff import StaffOut


class AvailabilityRequest(CamelModel):
    salon_id: str
    service_ids: list[str] = Field(min_length=1)
    start_date: int = Field(description="Epoch milliseconds, e.g. JS Date.now()")

    def resolve_start_date(self, tz: ZoneInfo) -> date:
        return datetime.fromtimestamp(self.start_date / 1000, tz=tz).date()


class AvailabilityDayOut(CamelModel):
    date: date
    has_availability: bool
    available_times: list[str] = Field(default_factory=list)


class AvailabilityResponse(CamelModel):
    start_date: date
    days: list[AvailabilityDayOut] = Field(default_factory=list)


class CustomerInfo(CamelModel):
    name: str
    email: str
    phone: str
    note: str | None = None


class BookingCreateRequest(CamelModel):
    salon_id: str
    service_ids: list[str] = Field(min_length=1)
    booking_time: int = Field(description="Epoch milliseconds, e.g. JS Date.now()")
    customer: CustomerInfo

    def resolve_booking_datetime(self, tz: ZoneInfo) -> datetime:
        return datetime.fromtimestamp(self.booking_time / 1000, tz=tz)


class BookingConfirmOut(CamelModel):
    id: str
    reference: str
    status: str


class BookingSalonOut(CamelModel):
    name: str
    address: str
    img_url: str
    city: str
    phone: str
    email: str
    description: str


class ServiceSnapshotOut(CamelModel):
    id: str
    name: str
    duration_minutes: int
    price: float


class BookingOut(CamelModel):
    id: str
    reference: str
    salon_id: str
    salon: BookingSalonOut
    staff_id: str | None = None
    staff: StaffOut | None = None
    service_ids: list[str] = Field(default_factory=list)
    services_snapshot: list[ServiceSnapshotOut] = Field(default_factory=list)
    customer_name: str
    customer_phone: str
    customer_email: str
    note: str | None = None
    notes: str | None = None
    date: date
    start_time: time
    end_time: time
    status: str
    created_at: datetime
    total_price: float


class BookingCancelOut(CamelModel):
    id: str
    reference: str
    status: str


class BookingUpdateRequest(CamelModel):
    id: str
    booking_time: int = Field(description="Epoch milliseconds, e.g. JS Date.now()")

    def resolve_booking_datetime(self, tz: ZoneInfo) -> datetime:
        return datetime.fromtimestamp(self.booking_time / 1000, tz=tz)


# admin
class AdminBookingSearchRequest(CamelModel):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    customer: str | None = None
    # status: str


class AdminBookingCalendarRequest(CamelModel):
    start_date: date
    end_date: date
    staff_id: str | None = None
    unassigned_only: bool = False
    status: (
        Literal["pending", "confirmed", "completed", "cancelled"] | None
    ) = None

    @model_validator(mode="after")
    def validate_date_range(self):
        if self.end_date < self.start_date:
            raise ValueError("End date must be on or after start date")
        if (self.end_date - self.start_date).days > 30:
            raise ValueError("Calendar date range cannot exceed 31 days")
        if self.staff_id is not None and self.unassigned_only:
            raise ValueError("staffId and unassignedOnly cannot be used together")
        return self


class AdminBookingUpdateRequest(CamelModel):
    id: str
    staff_id: str | None = None
    status: Literal["pending", "confirmed", "completed", "cancelled"]
    date: date
    start_time: time
    end_time: time
    notes: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.end_time <= self.start_time:
            raise ValueError("End time must be later than start time")
        return self
