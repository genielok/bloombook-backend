from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models.booking import Booking
from app.models.salon import Salon
from app.models.user import User, UserRole
from app.schemas.booking import AdminBookingSearchRequest, BookingOut
from app.schemas.common import ListResponse
from app.security import get_current_admin_salon, get_current_user, require_role

router = APIRouter(prefix="/admin/booking", tags=["admin"])


@router.post("/list", response_model=ListResponse[BookingOut])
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
