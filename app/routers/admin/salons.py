import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Salon, SalonAvailability, User, UserRole
from app.schemas import ApiResponse, BookingSettingsUpdate, StudioCreate, StudioOut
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
            is_open=business_hour.is_open,
            start_time=(business_hour.start_time if business_hour.is_open else None),
            end_time=(business_hour.end_time if business_hour.is_open else None),
        )
        for business_hour in payload.business_hours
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


@router.get("/detail", response_model=ApiResponse[StudioOut])
def get_salon_info(
    current_admin: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    salon = (
        db.query(Salon)
        .options(selectinload(Salon.availabilities))
        .filter(Salon.owner_id == current_admin.id)
        .first()
    )
    if not salon:
        raise HTTPException(
            status_code=404,
            detail="Salon not found for the current admin",
        )

    return ApiResponse[StudioOut](
        data=salon,
        message="Salon info retrieved successfully",
    )


@router.post("/update-studio", response_model=ApiResponse[StudioOut])
def update_salon(
    payload: StudioCreate,
    current_admin: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    salon = db.query(Salon).filter(Salon.owner_id == current_admin.id).first()
    if not salon:
        raise HTTPException(
            status_code=404,
            detail="Salon not found for the current admin",
        )

    salon_data = payload.model_dump(
        by_alias=False,
        mode="json",
        exclude={"business_hours"},
    )
    for key, value in salon_data.items():
        setattr(salon, key, value)

    # Keep one stable row per weekday and update it in place.
    availability_by_day = {
        availability.day_of_week: availability
        for availability in salon.availabilities
    }
    for business_hour in payload.business_hours:
        availability = availability_by_day.get(business_hour.day_of_week)
        if availability is None:
            availability = SalonAvailability(day_of_week=business_hour.day_of_week)
            salon.availabilities.append(availability)

        availability.is_open = business_hour.is_open
        availability.start_time = (
            business_hour.start_time if business_hour.is_open else None
        )
        availability.end_time = (
            business_hour.end_time if business_hour.is_open else None
        )

    db.add(salon)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Error updating salon",
        )

    db.refresh(salon)

    return ApiResponse[StudioOut](
        data=salon,
        message="Studio updated successfully",
    )
