import logging
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session, selectinload

from app.crud import get_weekly_availability
from app.database import get_db
from app.models import Salon, Service
from app.schemas import (
    ApiResponse,
    AvailabilityRequest,
    AvailabilityResponse,
    ListResponse,
    StudioDetailsOut,
    StudioOut,
    StudioSearchRequest,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/salons", tags=["salons"])


# POST 沙龙列表/搜索（不传过滤条件即为列表）
@router.post("/search", response_model=ListResponse[StudioOut])
def search_salons(
    payload: StudioSearchRequest,
    db: Session = Depends(get_db),
):
    query = db.query(Salon).options(selectinload(Salon.availabilities))

    if payload.search_text and payload.search_text.strip():
        search_pattern = f"%{payload.search_text.strip()}%"

        query = query.filter(
            or_(
                Salon.name.ilike(search_pattern),
                Salon.description.ilike(search_pattern),
                Salon.category.ilike(search_pattern),
            )
        )

    if payload.location and payload.location.strip():
        location_pattern = f"%{payload.location.strip()}%"

        query = query.filter(
            or_(
                Salon.city.ilike(location_pattern),
                Salon.address.ilike(location_pattern),
            )
        )

    if payload.category:
        query = query.filter(Salon.category == payload.category)

    total = query.count()
    salons = query.offset(payload.offset).limit(payload.limit).all()

    return ListResponse[StudioOut](
        data=salons,
        total=total,
        message="Studios retrieved successfully",
    )


@router.get("/details/{id}", response_model=ApiResponse[StudioDetailsOut])
def get_salon_details(id: str, db: Session = Depends(get_db)):
    salon = (
        db.query(Salon)
        .options(
            selectinload(
                Salon.service_items.and_(Service.active.is_(True))
            ),
            selectinload(Salon.availabilities),
        )
        .filter(Salon.id == id)
        .first()
    )

    if not salon:
        raise HTTPException(status_code=404, detail="Studio not found")

    return ApiResponse[StudioDetailsOut](
        data=salon,
        message="Studio details retrieved successfully",
    )


@router.post("/availability", response_model=ApiResponse[AvailabilityResponse])
def get_salon_availability(payload: AvailabilityRequest, db: Session = Depends(get_db)):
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

    start_date = payload.resolve_start_date(ZoneInfo(salon.timezone))
    days = get_weekly_availability(db, payload.salon_id, duration_minutes, start_date)

    return ApiResponse[AvailabilityResponse](
        data=AvailabilityResponse(start_date=start_date, days=days),
        message="Availability retrieved successfully",
    )
