from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends
from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Booking, Salon
from app.schemas.common import ApiResponse
from app.schemas.dashboard import AdminDashboardOut, DashboardRevenueDayOut
from app.security import get_current_admin_salon

router = APIRouter(prefix="/admin/dashboard", tags=["admin"])


@router.get("", response_model=ApiResponse[AdminDashboardOut])
def get_admin_dashboard(
    db: Session = Depends(get_db),
    salon: Salon = Depends(get_current_admin_salon),
):
    now = datetime.now(ZoneInfo(salon.timezone))
    today = now.date()
    current_time = now.time().replace(tzinfo=None)
    month_start = today.replace(day=1)
    chart_start = today - timedelta(days=6)

    today_bookings = (
        db.query(Booking)
        .options(
            selectinload(Booking.salon),
            selectinload(Booking.staff),
        )
        .filter(
            Booking.salon_id == salon.id,
            Booking.date == today,
            Booking.status != "cancelled",
        )
        .order_by(Booking.start_time.asc())
        .all()
    )

    upcoming_bookings_count = (
        db.query(Booking)
        .filter(
            Booking.salon_id == salon.id,
            Booking.status.in_(("pending", "confirmed")),
            or_(
                Booking.date > today,
                and_(
                    Booking.date == today,
                    Booking.start_time >= current_time,
                ),
            ),
        )
        .count()
    )

    completed_this_month = db.query(Booking).filter(
        Booking.salon_id == salon.id,
        Booking.status == "completed",
        Booking.date >= month_start,
        Booking.date <= today,
    )
    completed_this_month_count = completed_this_month.count()
    revenue_this_month = (
        completed_this_month.with_entities(
            func.coalesce(func.sum(Booking.total_price), 0)
        ).scalar()
        or 0
    )

    revenue_rows = (
        db.query(
            Booking.date,
            func.coalesce(func.sum(Booking.total_price), 0),
        )
        .filter(
            Booking.salon_id == salon.id,
            Booking.status == "completed",
            Booking.date >= chart_start,
            Booking.date <= today,
        )
        .group_by(Booking.date)
        .all()
    )
    revenue_by_date = {booking_date: amount for booking_date, amount in revenue_rows}
    revenue_last_7_days = [
        DashboardRevenueDayOut(
            date=chart_start + timedelta(days=offset),
            amount=float(
                revenue_by_date.get(chart_start + timedelta(days=offset), 0)
            ),
        )
        for offset in range(7)
    ]

    dashboard = AdminDashboardOut(
        revenue_this_month=float(revenue_this_month),
        revenue_last_7_days=revenue_last_7_days,
        today_bookings_count=len(today_bookings),
        upcoming_bookings_count=upcoming_bookings_count,
        completed_this_month_count=completed_this_month_count,
        today_bookings=today_bookings,
    )

    return ApiResponse[AdminDashboardOut](
        data=dashboard,
        total=len(today_bookings),
        message="Dashboard retrieved successfully",
    )
