from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Cookie, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User, UserRole
from app.models.salon import Salon

bearer_scheme = HTTPBearer(auto_error=False)

CLIENT_ACCESS_TOKEN_COOKIE = "client_access_token"
ADMIN_ACCESS_TOKEN_COOKIE = "admin_access_token"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(user_id: str) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {"sub": user_id, "exp": expires_at}
    return jwt.encode(
        payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
    )


def _get_user_from_token(token: str | None, db: Session) -> User | None:
    if token is None:
        return None
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.PyJWTError:
        return None

    user_id = payload.get("sub")
    if user_id is None:
        return None

    return db.query(User).filter(User.id == user_id).first()


# Client browser sessions use client_access_token. Postman can use Bearer JWT.
def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    client_access_token: str | None = Cookie(
        default=None,
        alias=CLIENT_ACCESS_TOKEN_COOKIE,
    ),
    db: Session = Depends(get_db),
) -> User:
    bearer_token = credentials.credentials if credentials is not None else None
    user = _get_user_from_token(client_access_token or bearer_token, db)

    if user is None or user.role != UserRole.client.value:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


def get_current_authenticated_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    client_access_token: str | None = Cookie(
        default=None,
        alias=CLIENT_ACCESS_TOKEN_COOKIE,
    ),
    admin_access_token: str | None = Cookie(
        default=None,
        alias=ADMIN_ACCESS_TOKEN_COOKIE,
    ),
    db: Session = Depends(get_db),
) -> User:
    """Accept either authenticated client or admin sessions."""
    bearer_token = credentials.credentials if credentials is not None else None
    for token in (client_access_token, admin_access_token, bearer_token):
        user = _get_user_from_token(token, db)
        if user is not None:
            return user

    raise HTTPException(status_code=401, detail="Not authenticated")


# for client, dont need login, return None if not login
def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    client_access_token: str | None = Cookie(
        default=None,
        alias=CLIENT_ACCESS_TOKEN_COOKIE,
    ),
    db: Session = Depends(get_db),
) -> User | None:
    bearer_token = credentials.credentials if credentials is not None else None
    user = _get_user_from_token(client_access_token or bearer_token, db)
    if user is None or user.role != UserRole.client.value:
        return None
    return user


def require_role(*roles: UserRole):
    allowed = {role.value for role in roles}

    def dependency(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        admin_access_token: str | None = Cookie(
            default=None,
            alias=ADMIN_ACCESS_TOKEN_COOKIE,
        ),
        db: Session = Depends(get_db),
    ) -> User:
        bearer_token = credentials.credentials if credentials is not None else None
        current_user = _get_user_from_token(admin_access_token or bearer_token, db)
        if current_user is None:
            raise HTTPException(status_code=401, detail="Not authenticated")
        if current_user.role not in allowed:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user

    return dependency


def get_current_admin_salon(
    current_admin: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
) -> Salon:
    salon = db.query(Salon).filter(Salon.owner_id == current_admin.id).first()

    if salon is None:
        raise HTTPException(
            status_code=404,
            detail="Admin does not own a salon",
        )

    return salon
