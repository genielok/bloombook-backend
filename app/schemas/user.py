from pydantic import EmailStr, Field

from app.schemas.common import CamelModel


class UserRegisterRequest(CamelModel):
    email: EmailStr
    password: str = Field(min_length=8)
    name: str


class AdminUpdateRequest(CamelModel):
    email: EmailStr | None = None
    password: str | None = None
    name: str | None = None


class UserLoginRequest(CamelModel):
    email: EmailStr
    password: str


class UserUpdateRequest(CamelModel):
    name: str | None = None
    avatar_img: str | None = None
    phone: str | None = None


class UserOut(CamelModel):
    id: str
    email: str
    name: str
    avatar_img: str | None = None
    phone: str | None = None
    role: str
    is_demo: bool = False


class TokenResponse(CamelModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
