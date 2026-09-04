import logging

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.database import get_db
from app.demo import is_demo_admin
from app.models.user import User, UserRole
from app.schemas.common import ApiResponse
from app.schemas.user import (
    TokenResponse,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
    AdminUpdateRequest,
)
from app.security import (
    ADMIN_ACCESS_TOKEN_COOKIE,
    create_access_token,
    hash_password,
    require_role,
    verify_password,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/user", tags=["admin"])


def _user_out(user: User) -> UserOut:
    return UserOut.model_validate(user).model_copy(
        update={"is_demo": is_demo_admin(user)}
    )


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
        data=TokenResponse(access_token=token, user=_user_out(user)),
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
        key=ADMIN_ACCESS_TOKEN_COOKIE,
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
            user=_user_out(user),
        ),
        message="Login successful",
    )


@router.post("/logout", response_model=ApiResponse[None])
def logout(response: Response):
    response.delete_cookie(
        key=ADMIN_ACCESS_TOKEN_COOKIE,
        httponly=True,
        secure=False,  # Production HTTPS: True
        samesite="lax",
        path="/",
    )
    return ApiResponse[None](message="Logout successful")


# get current admin user, auto check role, if not admin, return 403
@router.get("/me", response_model=ApiResponse[UserOut])
def get_current_admin_user(
    current_user: User = Depends(require_role(UserRole.admin)),
):
    return ApiResponse[UserOut](
        data=_user_out(current_user),
        message="Current admin user retrieved successfully",
    )


# update admin account info, only allow update name, email
@router.post("/update-account", response_model=ApiResponse[UserOut])
def update_current_admin_user(
    payload: AdminUpdateRequest,
    current_user: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    if is_demo_admin(current_user):
        raise HTTPException(
            status_code=403,
            detail="Account changes are disabled in demo mode",
        )

    if payload.email:
        current_user.email = payload.email
    if payload.name:
        current_user.name = payload.name
    if payload.password:
        current_user.password_hash = hash_password(payload.password)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered")
    except OperationalError as exc:
        db.rollback()
        logger.exception("Database error updating admin user: id=%s", current_user.id)
        if "database is locked" in str(exc).lower():
            raise HTTPException(
                status_code=503,
                detail="Database is busy; please retry shortly",
            )
        raise

    db.refresh(current_user)

    return ApiResponse[UserOut](
        data=_user_out(current_user),
        message="Admin user updated successfully",
    )
