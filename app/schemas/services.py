from pydantic import ConfigDict, Field

from app.schemas.common import CamelModel, Category


class ServiceCreate(CamelModel):
    name: str
    category: str
    duration_minutes: int = Field(ge=1, le=240)
    price: float = Field(ge=0.0, le=10000.0)
    description: str | None = None
    active: bool = True


class ServiceOut(ServiceCreate):
    id: str


class ServiceUpdate(CamelModel):
    id: str
    name: str
    category: str
    duration_minutes: int = Field(ge=1, le=240)
    price: float = Field(ge=0.0, le=10000.0)
    description: str | None = None
    active: bool


class ServiceStatusUpdate(CamelModel):
    id: str
    active: bool


class ServicesSearchRequest(CamelModel):
    search_text: str | None = None
    category: Category | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    model_config = ConfigDict(use_enum_values=True)
