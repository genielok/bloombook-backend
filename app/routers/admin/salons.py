import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Salon, SalonAvailability, User, UserRole
from app.schemas import ApiResponse, StudioCreate, StudioOut
from app.security import require_role

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/salons", tags=["admin"])


@router.post("/create", response_model=ApiResponse[StudioOut], status_code=201)
def create_salon(
    payload: StudioCreate,
    current_admin: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    existing_salon = db.query(Salon).filter(Salon.owner_id == current_admin.id).first()
    if existing_salon:
        raise HTTPException(
            status_code=409,
            detail="Admin already owns a salon",
        )

    salon_data = payload.model_dump(
        by_alias=False,
        mode="json",
        exclude={"business_hours"},
    )
    salon = Salon(
        **salon_data,
        owner_id=current_admin.id,
    )
    salon.availabilities = [
        SalonAvailability(
            day_of_week=business_hour.day_of_week,
            start_time=business_hour.start_time,
            end_time=business_hour.end_time,
            capacity=business_hour.capacity,
            slot_interval_minutes=business_hour.slot_interval_minutes,
        )
        for business_hour in payload.business_hours
        if business_hour.is_open
    ]

    db.add(salon)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Admin already owns a salon",
        )

    db.refresh(salon)

    return ApiResponse[StudioOut](
        data=salon,
        message="Studio created successfully",
    )
