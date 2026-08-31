from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Salon, Staff
from app.schemas.common import ApiResponse, ListResponse
from app.schemas.staff import StaffDeleteRequest, StaffInput, StaffOut, StaffUpdate
from app.security import get_current_admin_salon

router = APIRouter(prefix="/admin/staff", tags=["admin"])


def _active_staff_email_exists(
    db: Session,
    salon_id: str,
    email: str,
    exclude_staff_id: str | None = None,
) -> bool:
    query = db.query(Staff.id).filter(
        Staff.salon_id == salon_id,
        Staff.is_active.is_(True),
        func.lower(Staff.email) == email.lower(),
    )
    if exclude_staff_id is not None:
        query = query.filter(Staff.id != exclude_staff_id)
    return query.first() is not None


@router.get("", response_model=ListResponse[StaffOut])
def get_staff_list(
    db: Session = Depends(get_db),
    salon: Salon = Depends(get_current_admin_salon),
):
    staff = (
        db.query(Staff)
        .filter(
            Staff.salon_id == salon.id,
            Staff.is_active.is_(True),
        )
        .order_by(Staff.name.asc())
        .all()
    )

    return ListResponse[StaffOut](
        data=staff,
        total=len(staff),
        message="Staff retrieved successfully",
    )


@router.post("/create", response_model=ApiResponse[StaffOut])
def create_staff(
    payload: StaffInput,
    db: Session = Depends(get_db),
    salon: Salon = Depends(get_current_admin_salon),
):
    if _active_staff_email_exists(db, salon.id, str(payload.email)):
        raise HTTPException(
            status_code=409,
            detail="Active staff member with this email already exists",
        )

    staff = Staff(
        salon_id=salon.id,
        **payload.model_dump(mode="json"),
    )
    db.add(staff)
    db.commit()
    db.refresh(staff)

    return ApiResponse[StaffOut](
        data=staff,
        total=1,
        message="Staff member created successfully",
    )


@router.post("/edit", response_model=ApiResponse[StaffOut])
def edit_staff(
    payload: StaffUpdate,
    db: Session = Depends(get_db),
    salon: Salon = Depends(get_current_admin_salon),
):
    staff = (
        db.query(Staff)
        .filter(
            Staff.id == payload.id,
            Staff.salon_id == salon.id,
            Staff.is_active.is_(True),
        )
        .first()
    )
    if staff is None:
        raise HTTPException(status_code=404, detail="Staff member not found")

    if _active_staff_email_exists(
        db,
        salon.id,
        str(payload.email),
        exclude_staff_id=staff.id,
    ):
        raise HTTPException(
            status_code=409,
            detail="Active staff member with this email already exists",
        )

    for field, value in payload.model_dump(
        mode="json",
        exclude={"id"},
    ).items():
        setattr(staff, field, value)

    db.commit()
    db.refresh(staff)

    return ApiResponse[StaffOut](
        data=staff,
        total=1,
        message="Staff member updated successfully",
    )


@router.post("/delete", response_model=ApiResponse[None])
def delete_staff(
    payload: StaffDeleteRequest,
    db: Session = Depends(get_db),
    salon: Salon = Depends(get_current_admin_salon),
):
    staff = (
        db.query(Staff)
        .filter(
            Staff.id == payload.id,
            Staff.salon_id == salon.id,
            Staff.is_active.is_(True),
        )
        .first()
    )
    if staff is None:
        raise HTTPException(status_code=404, detail="Staff member not found")

    staff.is_active = False
    db.commit()

    return ApiResponse[None](
        data=None,
        total=0,
        message="Staff member deleted successfully",
    )
