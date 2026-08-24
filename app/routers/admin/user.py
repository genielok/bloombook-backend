import logging

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.common import ApiResponse
from app.schemas.user import (
    TokenResponse,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
)
from app.security import create_access_token, hash_password, verify_password

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/user", tags=["admin"])


@router.post("/register", response_model=ApiResponse[TokenResponse], status_code=201)
def register(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        name=payload.name,
        role=UserRole.admin.value,
    )

    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered")
    except OperationalError as exc:
        db.rollback()
        logger.exception("Database error registering admin: email=%s", payload.email)
        if "database is locked" in str(exc).lower():
            raise HTTPException(
                status_code=503,
                detail="Database is busy; please retry shortly",
            )
        raise

    db.refresh(user)

    token = create_access_token(user.id)
    return ApiResponse[TokenResponse](
        data=TokenResponse(access_token=token, user=UserOut.model_validate(user)),
        message="Registration successful",
    )


@router.post("/login", response_model=ApiResponse[TokenResponse])
def login(
    payload: UserLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .filter(
            User.email == payload.email,
            User.role == UserRole.admin.value,
        )
        .first()
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token(user.id)

    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=False,  # dev: False；Live HTTPS == True
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
        path="/",
    )

    return ApiResponse[TokenResponse](
        data=TokenResponse(
            access_token=token,
            user=UserOut.model_validate(user),
        ),
        message="Login successful",
    )
