from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models import Booking, Salon, SalonAvailability, Service

WEEK_LENGTH_DAYS = 7


def is_booking_upcoming(booking: Booking) -> bool:
    if booking.status == "cancelled":
        return False

    now_local = datetime.now(ZoneInfo(booking.salon.timezone))
    booking_datetime = datetime.combine(
        booking.date, booking.start_time, tzinfo=ZoneInfo(booking.salon.timezone)
    )
    return booking_datetime >= now_local


def sync_service_tags(db: Session, salon_id: str) -> None:
    categories = (
        db.query(Service.service_category)
        .filter(
            Service.salon_id == salon_id,
            Service.active.is_(True),
        )
        .distinct()
        .all()
    )

    salon = db.query(Salon).filter(Salon.id == salon_id).one()
    salon.service_tags = sorted(category for (category,) in categories)


def add_minutes(value: time, minutes: int) -> time:
    return (datetime.combine(date.min, value) + timedelta(minutes=minutes)).time()


def get_weekly_availability(
    db: Session, salon_id: str, duration_minutes: int, start_date: date
) -> list[dict]:
    salon = db.query(Salon).filter(Salon.id == salon_id).one()
    days = []
    for offset in range(WEEK_LENGTH_DAYS):
        current_date = start_date + timedelta(days=offset)
        day_of_week = current_date.weekday()

        windows = (
            db.query(SalonAvailability)
            .filter(
                SalonAvailability.salon_id == salon_id,
                SalonAvailability.day_of_week == day_of_week,
                SalonAvailability.is_open.is_(True),
            )
            .all()
        )

        existing_bookings = (
            db.query(Booking)
            .filter(
                Booking.salon_id == salon_id,
                Booking.date == current_date,
                Booking.status != "cancelled",
            )
            .all()
        )

        available_times = []
        for window in windows:
            current_start = window.start_time
            while True:
                current_end = add_minutes(current_start, duration_minutes)
                if current_end > window.end_time:
                    break

                overlapping = sum(
                    1
                    for booking in existing_bookings
                    if booking.start_time < current_end
                    and booking.end_time > current_start
                )
                if overlapping < salon.capacity:
                    available_times.append(current_start.strftime("%H:%M"))

                current_start = add_minutes(
                    current_start,
                    salon.slot_interval_minutes,
                )

        days.append(
            {
                "date": current_date,
                "has_availability": len(available_times) > 0,
                "available_times": available_times,
            }
        )

    return days


def is_slot_bookable(
    db: Session,
    salon_id: str,
    booking_date: date,
    start_time: time,
    end_time: time,
    exclude_booking_id: str | None = None,
) -> bool:
    day_of_week = booking_date.weekday()

    salon = db.query(Salon).filter(Salon.id == salon_id).first()
    if salon is None:
        return False

    window = (
        db.query(SalonAvailability)
        .filter(
            SalonAvailability.salon_id == salon_id,
            SalonAvailability.day_of_week == day_of_week,
            SalonAvailability.is_open.is_(True),
            SalonAvailability.start_time <= start_time,
            SalonAvailability.end_time >= end_time,
        )
        .first()
    )
    if window is None:
        return False

    query = db.query(Booking).filter(
        Booking.salon_id == salon_id,
        Booking.date == booking_date,
        Booking.status != "cancelled",
        Booking.start_time < end_time,
        Booking.end_time > start_time,
    )
    if exclude_booking_id is not None:
        query = query.filter(Booking.id != exclude_booking_id)

    overlapping = query.count()

    return overlapping < salon.capacity
