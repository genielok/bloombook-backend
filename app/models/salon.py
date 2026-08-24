import uuid
from datetime import time
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    Time,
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
    )

    bookings: Mapped[list["Booking"]] = relationship(
        "Booking",
        back_populates="salon",
        cascade="all, delete-orphan",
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

    salon: Mapped["Salon"] = relationship(
        "Salon",
        back_populates="service_items",
    )


class SalonAvailability(Base):
    """沙龙每周固定营业时间窗口；具体某次预约占用哪段时间由未来的 Booking 表管理。"""

    __tablename__ = "salon_availabilities"
    __table_args__ = (CheckConstraint("start_time < end_time"),)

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
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)

    # 该时间窗口允许同时存在的最大预约数（对应工位/员工数），admin 可配置
    capacity: Mapped[int] = mapped_column(Integer, default=1)

    # 生成可选时间点的间隔（分钟）15 / 60 分钟），
    slot_interval_minutes: Mapped[int] = mapped_column(Integer, default=30)

    salon: Mapped["Salon"] = relationship(
        "Salon",
        back_populates="availabilities",
    )
