from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload

from app.crud import is_slot_bookable
from app.database import get_db
from app.models.booking import Booking
from app.models.salon import Salon
from app.schemas.booking import (
    AdminBookingSearchRequest,
    AdminBookingUpdateRequest,
    BookingOut,
)
from app.schemas.common import ApiResponse, ListResponse
from app.security import get_current_admin_salon

router = APIRouter(prefix="/admin/bookings", tags=["admin"])


@router.post("/list", response_model=ListResponse[BookingOut])
@router.post(
    "/admin/booking/list",
    response_model=ListResponse[BookingOut],
    include_in_schema=False,
)
def get_booking_list(
    payload: AdminBookingSearchRequest,
    db: Session = Depends(get_db),
    salon: Salon = Depends(get_current_admin_salon),
):
    query = (
        db.query(Booking)
        .options(selectinload(Booking.salon))
        .filter(Booking.salon_id == salon.id)
    )

    total = query.count()

    bookings = (
        query.order_by(Booking.created_at.desc())
        .offset(payload.offset)
        .limit(payload.limit)
        .all()
    )

    return ListResponse[BookingOut](
        data=bookings,
        total=total,
        message="Bookings retrieved successfully",
    )


@router.get("/{id}", response_model=ApiResponse[BookingOut])
def get_booking_detail(
    id: str,
    db: Session = Depends(get_db),
    salon: Salon = Depends(get_current_admin_salon),
):
    booking = (
        db.query(Booking)
        .options(selectinload(Booking.salon))
        .filter(
            Booking.id == id,
            Booking.salon_id == salon.id,
        )
        .first()
    )

    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")

    return ApiResponse[BookingOut](
        data=booking,
        message="Booking retrieved successfully",
    )


@router.post("/update", response_model=ApiResponse[BookingOut])
def update_booking(
    payload: AdminBookingUpdateRequest,
    db: Session = Depends(get_db),
    salon: Salon = Depends(get_current_admin_salon),
):
    id = payload.id
    booking = (
        db.query(Booking)
        .options(selectinload(Booking.salon))
        .filter(
            Booking.id == id,
            Booking.salon_id == salon.id,
        )
        .first()
    )

    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")

    if payload.status != "cancelled" and not is_slot_bookable(
        db,
        salon.id,
        payload.date,
        payload.start_time,
        payload.end_time,
        exclude_booking_id=booking.id,
    ):
        raise HTTPException(
            status_code=409,
            detail="Selected time slot is no longer available",
        )

    booking.status = payload.status
    booking.date = payload.date
    booking.start_time = payload.start_time
    booking.end_time = payload.end_time
    booking.notes = payload.notes
    db.commit()
    db.refresh(booking)

    return ApiResponse[BookingOut](
        data=booking,
        message="Booking updated successfully",
    )
