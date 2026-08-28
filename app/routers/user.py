import logging

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserRole
from app.schemas import (
    ApiResponse,
    TokenResponse,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
    UserUpdateRequest,
)
from app.security import (
    CLIENT_ACCESS_TOKEN_COOKIE,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.storage import delete_upload, save_upload

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/user", tags=["users"])


@router.post("/register", response_model=ApiResponse[TokenResponse], status_code=201)
def register(
    payload: UserRegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        name=payload.name,
    )

    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered")

    db.refresh(user)

    token = create_access_token(user.id)
    response.set_cookie(
        key=CLIENT_ACCESS_TOKEN_COOKIE,
        value=token,
        httponly=True,
        secure=False,  # Production HTTPS: True
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
        path="/",
    )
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
            User.role == UserRole.client.value,
        )
        .first()
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token(user.id)
    response.set_cookie(
        key=CLIENT_ACCESS_TOKEN_COOKIE,
        value=token,
        httponly=True,
        secure=False,  # Production HTTPS: True
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
        path="/",
    )
    return ApiResponse[TokenResponse](
        data=TokenResponse(access_token=token, user=UserOut.model_validate(user)),
        message="Login successful",
    )


@router.get("/me", response_model=ApiResponse[UserOut])
def get_me(current_user: User = Depends(get_current_user)):
    return ApiResponse[UserOut](
        data=UserOut.model_validate(current_user),
        message="User retrieved successfully",
    )


@router.post("/logout", response_model=ApiResponse[None])
def logout(response: Response):
    response.delete_cookie(
        key=CLIENT_ACCESS_TOKEN_COOKIE,
        httponly=True,
        secure=False,  # Production HTTPS: True
        samesite="lax",
        path="/",
    )
    return ApiResponse[None](message="Logout successful")


@router.post("/update_profile", response_model=ApiResponse[UserOut])
def update_profile(
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.name is not None:
        current_user.name = payload.name

    if payload.avatar_img is not None:
        current_user.avatar_img = payload.avatar_img

    if payload.phone is not None:
        current_user.phone = payload.phone

    db.commit()
    db.refresh(current_user)

    return ApiResponse[UserOut](
        data=UserOut.model_validate(current_user),
        message="Profile updated successfully",
    )


@router.post("/delete")
def delete(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.delete(current_user)
    db.commit()
    return ApiResponse(message="User deleted successfully")
