import logging
from decimal import Decimal
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.crud import add_minutes, is_booking_upcoming, is_slot_bookable
from app.database import get_db
from app.email import send_booking_confirmation_email
from app.models import Booking, Salon, Service, User
from app.schemas import (
    ApiResponse,
    BookingConfirmOut,
    BookingCreateRequest,
    BookingOut,
    ListResponse,
)
from app.schemas.booking import BookingCancelOut, BookingUpdateRequest
from app.security import get_current_user, get_current_user_optional

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("/create", response_model=ApiResponse[BookingConfirmOut], status_code=201)
def create_booking(
    payload: BookingCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    salon = db.query(Salon).filter(Salon.id == payload.salon_id).first()
    if not salon:
        raise HTTPException(status_code=404, detail="Studio not found")

    services = (
        db.query(Service)
        .filter(
            Service.id.in_(payload.service_ids),
            Service.salon_id == payload.salon_id,
            Service.active.is_(True),
        )
        .all()
    )
    if len(services) != len(set(payload.service_ids)):
        raise HTTPException(status_code=404, detail="Service not found")

    duration_minutes = sum(service.duration_minutes for service in services)
    total_price = sum(
        (service.price for service in services),
        start=Decimal("0.00"),
    )

    booking_dt = payload.resolve_booking_datetime(ZoneInfo(salon.timezone))
    booking_date = booking_dt.date()
    start_time = booking_dt.time()
    end_time = add_minutes(start_time, duration_minutes)

    if not is_slot_bookable(db, payload.salon_id, booking_date, start_time, end_time):
        raise HTTPException(
            status_code=409, detail="Selected time slot is no longer available"
        )

    booking = Booking(
        salon_id=payload.salon_id,
        user_id=current_user.id if current_user else None,
        service_ids=payload.service_ids,
        services_snapshot=[
            {
                "id": service.id,
                "name": service.name,
                "duration_minutes": service.duration_minutes,
                "price": float(service.price),
            }
            for service in services
        ],
        date=booking_date,
        start_time=start_time,
        end_time=end_time,
        customer_name=payload.customer.name,
        customer_phone=payload.customer.phone,
        customer_email=payload.customer.email,
        note=payload.customer.note,
        total_price=total_price,
    )

    db.add(booking)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.exception(
            "Integrity error creating booking: salon_id=%s, service_ids=%s, booking_time=%s",
            payload.salon_id,
            payload.service_ids,
            payload.booking_time,
        )
        raise HTTPException(
            status_code=409, detail="Booking with conflicting data already exists"
        )
    except Exception:
        db.rollback()
        logger.exception(
            "Unexpected error creating booking: salon_id=%s, service_ids=%s, booking_time=%s",
            payload.salon_id,
            payload.service_ids,
            payload.booking_time,
        )
        raise HTTPException(status_code=500, detail="Failed to create booking")

    db.refresh(booking)

    background_tasks.add_task(send_booking_confirmation_email, booking, salon)

    return ApiResponse[BookingConfirmOut](
        data=booking, message="Booking created successfully"
    )


@router.get("", response_model=ListResponse[BookingOut])
def get_my_bookings(
    type: Literal["upcoming", "history"] | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bookings = (
        db.query(Booking)
        .options(selectinload(Booking.salon))
        .filter(Booking.user_id == current_user.id)
        .all()
    )

    if type == "upcoming":
        bookings = [b for b in bookings if is_booking_upcoming(b)]
        bookings.sort(key=lambda b: b.created_at, reverse=True)
    elif type == "history":
        bookings = [b for b in bookings if not is_booking_upcoming(b)]
        bookings.sort(key=lambda b: (b.date, b.start_time), reverse=True)
    else:
        bookings.sort(key=lambda b: (b.date, b.start_time), reverse=True)

    return ListResponse[BookingOut](
        data=bookings,
        total=len(bookings),
        message="Bookings retrieved successfully",
    )


@router.get("/{id}", response_model=ApiResponse[BookingOut])
def get_booking(id: str, db: Session = Depends(get_db)):
    booking = (
        db.query(Booking)
        .options(selectinload(Booking.salon))
        .filter(Booking.id == id)
        .first()
    )

    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    return ApiResponse[BookingOut](
        data=booking, message="Booking retrieved successfully"
    )


@router.get("/by-reference/{reference}", response_model=ApiResponse[BookingOut])
def get_booking_by_reference(reference: str, db: Session = Depends(get_db)):
    booking = (
        db.query(Booking)
        .options(selectinload(Booking.salon))
        .filter(Booking.reference == reference.upper())
        .first()
    )

    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    return ApiResponse[BookingOut](
        data=booking, message="Booking retrieved successfully"
    )


@router.post("/{id}/cancel", response_model=ApiResponse[BookingCancelOut])
def cancel_booking(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = (
        db.query(Booking)
        .options(selectinload(Booking.salon))
        .filter(Booking.id == id, Booking.user_id == current_user.id)
        .first()
    )

    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    if booking.status == "cancelled":
        raise HTTPException(status_code=409, detail="Booking already cancelled")

    if not is_booking_upcoming(booking):
        raise HTTPException(status_code=409, detail="Cannot cancel a past booking")

    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)

    return ApiResponse[BookingCancelOut](
        data=booking, message="Booking cancelled successfully"
    )


@router.post("/reschedule", response_model=ApiResponse[BookingOut])
def reschedule_booking(
    payload: BookingUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = (
        db.query(Booking)
        .options(selectinload(Booking.salon))
        .filter(Booking.id == payload.id, Booking.user_id == current_user.id)
        .first()
    )

    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    if booking.status not in ("pending", "confirmed"):
        raise HTTPException(
            status_code=409,
            detail="Only pending or confirmed bookings can be rescheduled",
        )

    duration_minutes = sum(
        service["duration_minutes"] for service in booking.services_snapshot
    )

    booking_dt = payload.resolve_booking_datetime(ZoneInfo(booking.salon.timezone))
    new_date = booking_dt.date()
    new_start_time = booking_dt.time()
    new_end_time = add_minutes(new_start_time, duration_minutes)

    if not is_slot_bookable(
        db,
        booking.salon_id,
        new_date,
        new_start_time,
        new_end_time,
        exclude_booking_id=booking.id,
    ):
        raise HTTPException(
            status_code=409, detail="Selected time slot is no longer available"
        )

    booking.date = new_date
    booking.start_time = new_start_time
    booking.end_time = new_end_time

    db.commit()
    db.refresh(booking)

    return ApiResponse[BookingOut](
        data=booking, message="Booking rescheduled successfully"
    )
