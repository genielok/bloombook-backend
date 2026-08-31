import secrets
import uuid
from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    JSON,
    Numeric,
    String,
    Text,
    Time,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

_REFERENCE_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # 排除易混淆的字母 I/L/O/U


def generate_booking_reference() -> str:
    return "".join(secrets.choice(_REFERENCE_ALPHABET) for _ in range(8))


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        index=True,
        default=lambda: str(uuid.uuid4()),
    )

    # 给客户看的短码，UUID 不适合让人念/输入
    reference: Mapped[str] = mapped_column(
        String(10),
        unique=True,
        index=True,
        default=generate_booking_reference,
    )

    salon_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("salons.id"),
        index=True,
        nullable=False,
    )
    # 未登录也能下单（guest checkout），登录用户下单时才会写入，用于 "我的预约" 列表查询
    user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id"),
        index=True,
        nullable=True,
    )
    staff_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("staff.id"),
        index=True,
        nullable=True,
    )
    # 一次预约可能包含多个 service，不建外键关联（历史记录不应跟活跃 service 数据强绑定），只存 id 列表
    service_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    # 下单时每个 service 的名字/时长/价格快照，即使之后 service 改名/改价/被删也不影响这条预约记录
    services_snapshot: Mapped[list[dict]] = mapped_column(JSON, nullable=False)
    total_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        server_default=text("0"),
    )

    customer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    customer_phone: Mapped[str] = mapped_column(String(30), nullable=False)
    customer_email: Mapped[str] = mapped_column(String(255), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Staff-only notes; kept separate from the customer's booking note.
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)

    status: Mapped[str] = mapped_column(String(20), default="confirmed")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    salon: Mapped["Salon"] = relationship("Salon", back_populates="bookings")
    staff: Mapped["Staff | None"] = relationship("Staff", back_populates="bookings")
