"""Generate realistic bookings for the public demo studio.

Usage: python seed_demo_bookings.py   (after seed_db.py)

Replaces ALL bookings of the demo studio (DEMO_ADMIN_EMAIL) with:
- completed bookings over the past 7 days (fills the revenue chart)
- confirmed bookings for today and the next 6 days (dashboard + calendar)
Dates are relative to today in Europe/Berlin, so re-run it whenever the demo
data gets stale. Other studios are not touched.
"""
import random
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.config import settings
from app.database import SessionLocal
from app.models import Booking, SalonAvailability, Service, Staff, User

CUSTOMERS = [
    "Emma Müller", "Lukas Schmidt", "Sophie Wagner", "Leon Becker",
    "Hannah Hoffmann", "Felix Klein", "Marie Wolf", "Paul Neumann",
    "Lena Schwarz", "Noah Zimmermann", "Clara Braun", "Ben Krüger",
    "Ida Hartmann", "Elias Lange", "Mila Werner",
]


def email_for(name: str) -> str:
    first = name.split()[0].lower()
    return first.translate(str.maketrans({"ü": "ue", "ö": "oe", "ä": "ae"})) + "@example.com"


def main() -> None:
    rnd = random.Random(42)
    db = SessionLocal()
    try:
        demo_email = settings.demo_admin_email.strip().lower()
        user = db.query(User).filter(User.email == demo_email).first()
        if user is None or user.salon is None:
            raise SystemExit("Demo account/studio not found — run seed_db.py first")
        salon = user.salon

        services = db.query(Service).filter(Service.salon_id == salon.id, Service.active.is_(True)).all()
        staff = db.query(Staff).filter(Staff.salon_id == salon.id, Staff.is_active.is_(True)).all()
        hours = {
            a.day_of_week: (a.start_time, a.end_time)
            for a in db.query(SalonAvailability).filter(SalonAvailability.salon_id == salon.id)
            if a.is_open
        }
        if not services or not hours:
            raise SystemExit("Demo studio has no services or opening hours")

        removed = db.query(Booking).filter(Booking.salon_id == salon.id).delete(synchronize_session=False)

        now = datetime.now(ZoneInfo(salon.timezone))
        today = now.date()
        created = 0
        for offset in range(-7, 7):
            day: date = today + timedelta(days=offset)
            if day.weekday() not in hours:
                continue
            open_t, close_t = hours[day.weekday()]
            # candidate start times every 30 min, leaving room for the service
            starts = []
            t = datetime.combine(day, open_t)
            while t + timedelta(minutes=60) <= datetime.combine(day, close_t):
                starts.append(t)
                t += timedelta(minutes=30)
            per_day = 3 if offset < 0 else 4
            for start in sorted(rnd.sample(starts, k=min(per_day, len(starts)))):
                service = rnd.choice(services)
                end = start + timedelta(minutes=service.duration_minutes)
                if end.time() > close_t or end.date() != day:
                    continue
                in_past = start.replace(tzinfo=now.tzinfo) < now
                status = "completed" if in_past else "confirmed"
                if offset < 0 and rnd.random() < 0.1:
                    status = "cancelled"
                name = CUSTOMERS[created % len(CUSTOMERS)]
                db.add(
                    Booking(
                        salon_id=salon.id,
                        staff_id=rnd.choice(staff).id if staff and rnd.random() < 0.8 else None,
                        service_ids=[service.id],
                        services_snapshot=[{
                            "id": service.id,
                            "name": service.name,
                            "duration_minutes": service.duration_minutes,
                            "price": float(service.price),
                        }],
                        total_price=service.price,
                        customer_name=name,
                        customer_phone=f"+49 151 {rnd.randint(1000000, 9999999)}",
                        customer_email=email_for(name),
                        date=day,
                        start_time=start.time(),
                        end_time=end.time(),
                        status=status,
                        created_at=datetime.combine(day, time(8)) - timedelta(days=3),
                    )
                )
                created += 1
        db.commit()
        print(f"✅ {salon.name}: removed {removed}, created {created} bookings "
              f"({today - timedelta(days=7)} → {today + timedelta(days=6)})")
    finally:
        db.close()


if __name__ == "__main__":
    main()
