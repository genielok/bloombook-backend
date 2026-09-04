from datetime import time
from decimal import Decimal

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Booking, Salon, SalonAvailability, Service, Staff, User
from app.models.user import UserRole

DEMO_ADMIN_NAME = "BloomBook Demo Admin"
DEMO_ADMIN_PASSWORD_HASH = (
    "$2b$12$/rEREkmMPB6sQCX/I5xxNutmpV1IDyAr42gUyzIGVsW0YrYtEvdJa"
)


def is_demo_admin(user: User) -> bool:
    demo_email = settings.demo_admin_email.strip().lower()
    return bool(
        demo_email
        and user.role == UserRole.admin.value
        and user.email.strip().lower() == demo_email
    )


def reset_demo_data(db: Session) -> None:
    """Restore only the public demo tenant to its initial state."""
    demo_email = settings.demo_admin_email.strip().lower()
    user = db.query(User).filter(User.email == demo_email).first()
    if user is None or user.salon is None:
        raise LookupError("Demo account or studio does not exist")

    salon = user.salon

    db.query(Booking).filter(Booking.salon_id == salon.id).delete(
        synchronize_session=False
    )
    db.query(Service).filter(Service.salon_id == salon.id).delete(
        synchronize_session=False
    )
    db.query(Staff).filter(Staff.salon_id == salon.id).delete(
        synchronize_session=False
    )
    db.query(SalonAvailability).filter(
        SalonAvailability.salon_id == salon.id
    ).delete(synchronize_session=False)
    db.flush()

    user.name = DEMO_ADMIN_NAME
    user.password_hash = DEMO_ADMIN_PASSWORD_HASH
    user.avatar_img = None
    user.phone = "+49 30 555 0101"
    user.role = UserRole.admin.value

    salon.name = "Bloom & Glow Studio"
    salon.rating = "4.8"
    salon.review_num = 126
    salon.category = "hair"
    salon.city = "Berlin"
    salon.address = "Torstrasse 120, 10119 Berlin"
    salon.service_tags = ["hair"]
    salon.img_url = (
        "https://images.unsplash.com/photo-1560066984-138dadb4c035"
        "?auto=format&fit=crop&w=1600&q=80"
    )
    salon.description = (
        "A friendly Berlin studio offering modern cuts, colour and styling."
    )
    salon.phone = "+49 30 555 0102"
    salon.email = "hello@bloom-glow.example"
    salon.capacity = 2
    salon.slot_interval_minutes = 30

    services = [
        (
            "30000000-0000-4000-8000-000000000001",
            "Signature Haircut",
            Decimal("55.00"),
            60,
            "Consultation, wash, cut and finish.",
        ),
        (
            "30000000-0000-4000-8000-000000000002",
            "Colour Refresh",
            Decimal("89.00"),
            90,
            "Root colour refresh with professional finish.",
        ),
        (
            "30000000-0000-4000-8000-000000000003",
            "Event Styling",
            Decimal("65.00"),
            60,
            "Polished styling for events and special occasions.",
        ),
    ]
    db.add_all(
        [
            Service(
                id=service_id,
                salon_id=salon.id,
                name=name,
                service_category="hair",
                price=price,
                duration_minutes=duration,
                description=description,
                active=True,
            )
            for service_id, name, price, duration, description in services
        ]
    )

    staff_members = [
        (
            "40000000-0000-4000-8000-000000000001",
            "Mara Voss",
            "mara@bloom-glow.example",
            "+49 30 555 0111",
            "Senior Stylist",
            "Specialises in precision cuts and natural colour.",
        ),
        (
            "40000000-0000-4000-8000-000000000002",
            "Lina Hoffmann",
            "lina@bloom-glow.example",
            "+49 30 555 0112",
            "Stylist",
            "Loves modern styling and occasion looks.",
        ),
    ]
    db.add_all(
        [
            Staff(
                id=staff_id,
                salon_id=salon.id,
                name=name,
                email=email,
                phone=phone,
                role=role,
                bio=bio,
                is_active=True,
            )
            for staff_id, name, email, phone, role, bio in staff_members
        ]
    )

    hours = [
        (0, True, time(9), time(18)),
        (1, True, time(9), time(18)),
        (2, True, time(9), time(18)),
        (3, True, time(9), time(20)),
        (4, True, time(9), time(20)),
        (5, True, time(10), time(16)),
        (6, False, None, None),
    ]
    db.add_all(
        [
            SalonAvailability(
                id=f"50000000-0000-4000-8000-{day + 1:012d}",
                salon_id=salon.id,
                day_of_week=day,
                is_open=is_open,
                start_time=start,
                end_time=end,
            )
            for day, is_open, start, end in hours
        ]
    )

    db.commit()
