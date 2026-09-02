import uuid
from datetime import time
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.database import Base

# 目前只覆盖已知的德国城市，德国全境单一时区；城市不在表里时默认按柏林算
_CITY_TIMEZONES = {
    "berlin": "Europe/Berlin",
    "munich": "Europe/Berlin",
    "hamburg": "Europe/Berlin",
    "cologne": "Europe/Berlin",
    "frankfurt": "Europe/Berlin",
}


def resolve_timezone_from_city(city: str) -> str:
    return _CITY_TIMEZONES.get(city.strip().lower(), "Europe/Berlin")


class Salon(Base):
    __tablename__ = "salons"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        index=True,
        default=lambda: str(uuid.uuid4()),
    )

    name: Mapped[str] = mapped_column(String(120), index=True)
    rating: Mapped[str] = mapped_column(String(10), default="0.0")
    review_num: Mapped[int] = mapped_column(Integer, default=0)
    category: Mapped[str] = mapped_column(String(50), index=True)

    city: Mapped[str] = mapped_column(String(80), index=True)
    address: Mapped[str] = mapped_column(String(255))

    # 由 city 自动推出的 IANA 时区名，见下面的 _set_timezone_from_city
    timezone: Mapped[str] = mapped_column(String(50), default="Europe/Berlin")

    @validates("city")
    def _set_timezone_from_city(self, key, value):
        self.timezone = resolve_timezone_from_city(value)
        return value

    # 冗余缓存字段：应等于该沙龙下所有 Service.service_category 的去重集合，
    # 需要在 service 的 create/update/delete 逻辑里调用 crud.sync_service_tags 维护
    service_tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    img_url: Mapped[str] = mapped_column(String(500), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    phone: Mapped[str] = mapped_column(String(30), default="")
    email: Mapped[str] = mapped_column(String(255), default="")

    # MVP: one booking capacity and start interval shared by the whole salon.
    capacity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    slot_interval_minutes: Mapped[int] = mapped_column(
        Integer,
        default=30,
        nullable=False,
    )

    # 一个商户账号只能拥有一个 salon，见 owner 侧的 User.salon
    owner_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id"),
        unique=True,
        nullable=False,
        index=True,
    )

    owner: Mapped["User"] = relationship("User", back_populates="salon")

    service_items: Mapped[list["Service"]] = relationship(
        "Service",
        back_populates="salon",
        cascade="all, delete-orphan",
    )

    availabilities: Mapped[list["SalonAvailability"]] = relationship(
        "SalonAvailability",
        back_populates="salon",
        cascade="all, delete-orphan",
        order_by="SalonAvailability.day_of_week",
    )

    @property
    def business_hours(self) -> list["SalonAvailability"]:
        """Expose weekly hours under the API-facing businessHours name."""
        return self.availabilities

    bookings: Mapped[list["Booking"]] = relationship(
        "Booking",
        back_populates="salon",
        cascade="all, delete-orphan",
    )

    staff_members: Mapped[list["Staff"]] = relationship(
        "Staff",
        back_populates="salon",
    )


class Service(Base):
    __tablename__ = "services"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        index=True,
        default=lambda: str(uuid.uuid4()),
    )

    salon_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("salons.id"),
        index=True,
        nullable=False,
    )

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    service_category: Mapped[str] = mapped_column(String(50), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
    )

    salon: Mapped["Salon"] = relationship(
        "Salon",
        back_populates="service_items",
    )


class SalonAvailability(Base):
    """沙龙每周固定营业时间窗口；具体某次预约占用哪段时间由未来的 Booking 表管理。"""

    __tablename__ = "salon_availabilities"
    __table_args__ = (
        UniqueConstraint(
            "salon_id",
            "day_of_week",
            name="uq_salon_availability_day",
        ),
        CheckConstraint(
            "day_of_week BETWEEN 0 AND 6",
            name="ck_salon_availability_day",
        ),
        CheckConstraint(
            "(is_open = false AND start_time IS NULL AND end_time IS NULL) OR "
            "(is_open = true AND start_time IS NOT NULL AND end_time IS NOT NULL "
            "AND start_time < end_time)",
            name="ck_salon_availability_opening_times",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        index=True,
        default=lambda: str(uuid.uuid4()),
    )

    salon_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("salons.id"),
        index=True,
        nullable=False,
    )

    # 0=周一 ... 6=周日
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)
    is_open: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    start_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    end_time: Mapped[time | None] = mapped_column(Time, nullable=True)

    salon: Mapped["Salon"] = relationship(
        "Salon",
        back_populates="availabilities",
    )
