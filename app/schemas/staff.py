from pydantic import ConfigDict, EmailStr, Field

from app.schemas.common import CamelModel


class StaffInput(CamelModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    phone: str = Field(max_length=30)
    role: str = Field(min_length=1, max_length=120)
    bio: str = Field(max_length=2000)

    model_config = ConfigDict(str_strip_whitespace=True)


class StaffOut(StaffInput):
    id: str


class StaffUpdate(StaffInput):
    id: str


class StaffDeleteRequest(CamelModel):
    id: str
