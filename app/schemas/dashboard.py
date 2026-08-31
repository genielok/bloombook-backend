from datetime import date

from pydantic import Field

from app.schemas.booking import BookingOut
from app.schemas.common import CamelModel


class DashboardRevenueDayOut(CamelModel):
    date: date
    amount: float


class AdminDashboardOut(CamelModel):
    revenue_this_month: float = 0
    revenue_last_7_days: list[DashboardRevenueDayOut] = Field(default_factory=list)
    today_bookings_count: int = 0
    upcoming_bookings_count: int = 0
    completed_this_month_count: int = 0
    today_bookings: list[BookingOut] = Field(default_factory=list)
