from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.crud import sync_service_tags
from app.database import get_db
from app.models import Salon
from app.models.salon import Service
from app.schemas import ApiResponse
from app.schemas.common import ListResponse
from app.schemas.salon import ServiceOut
from app.schemas.services import (
    ServiceCreate,
    ServicesSearchRequest,
    ServiceStatusUpdate,
    ServiceUpdate,
)
from app.security import get_current_admin_salon

router = APIRouter(prefix="/admin/services", tags=["admin"])


@router.get("", response_model=ListResponse[ServiceOut])
def get_service_list(
    payload: ServicesSearchRequest = Depends(),
    db: Session = Depends(get_db),
    salon: Salon = Depends(get_current_admin_salon),
):
    query = db.query(Service).filter(Service.salon_id == salon.id)

    if payload.search_text and payload.search_text.strip():
        search_pattern = f"%{payload.search_text.strip()}%"
        query = query.filter(
            or_(
                Service.name.ilike(search_pattern),
                Service.service_category.ilike(search_pattern),
            )
        )

    if payload.category:
        query = query.filter(Service.service_category == payload.category)

    total = query.count()
    services = (
        query.order_by(Service.name.asc())
        .offset(payload.offset)
        .limit(payload.limit)
        .all()
    )

    return ListResponse[ServiceOut](
        data=services,
        total=total,
        message="Services retrieved successfully",
    )


@router.post("/create", response_model=ApiResponse[ServiceOut])
def create_service(
    payload: ServiceCreate,
    db: Session = Depends(get_db),
    salon: Salon = Depends(get_current_admin_salon),
):
    service = Service(
        salon_id=salon.id,
        name=payload.name,
        service_category=payload.category,
        duration_minutes=payload.duration_minutes,
        price=payload.price,
        description=payload.description or "",
        active=payload.active,
    )

    db.add(service)
    try:
        db.flush()
        sync_service_tags(db, salon.id)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Service with the same name already exists in this salon",
        )

    db.refresh(service)

    return ApiResponse[ServiceOut](
        data=ServiceOut.model_validate(service),
        message="Service created successfully",
    )


@router.post("/edit", response_model=ApiResponse[ServiceOut])
def edit_service(
    payload: ServiceUpdate,
    db: Session = Depends(get_db),
    salon: Salon = Depends(get_current_admin_salon),
):
    service = (
        db.query(Service)
        .filter(
            Service.id == payload.id,
            Service.salon_id == salon.id,
        )
        .first()
    )
    if service is None:
        raise HTTPException(status_code=404, detail="Service not found")

    service.name = payload.name
    service.service_category = payload.category
    service.duration_minutes = payload.duration_minutes
    service.price = payload.price
    service.description = payload.description or ""
    service.active = payload.active

    try:
        db.flush()
        sync_service_tags(db, salon.id)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Service with the same name already exists in this salon",
        )

    db.refresh(service)

    return ApiResponse[ServiceOut](
        data=ServiceOut.model_validate(service),
        message="Service updated successfully",
    )


@router.post("/status", response_model=ApiResponse[ServiceOut])
def update_service_status(
    payload: ServiceStatusUpdate,
    db: Session = Depends(get_db),
    salon: Salon = Depends(get_current_admin_salon),
):
    service = (
        db.query(Service)
        .filter(
            Service.id == payload.id,
            Service.salon_id == salon.id,
        )
        .first()
    )
    if service is None:
        raise HTTPException(status_code=404, detail="Service not found")

    service.active = payload.active
    sync_service_tags(db, salon.id)
    db.commit()
    db.refresh(service)

    return ApiResponse[ServiceOut](
        data=ServiceOut.model_validate(service),
        message="Service status updated successfully",
    )
