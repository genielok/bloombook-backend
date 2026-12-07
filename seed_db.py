"""数据库种子数据脚本

用法: python seed_db.py   (先运行 alembic upgrade head)

- 创建 demo 管理员账号及其店铺 (登录信息见 README)
- 创建若干示例店铺，每家店有独立的店主账号、服务、员工和营业时间
可重复执行：按邮箱判断，已存在的账号/店铺会跳过。
"""
from datetime import time
from decimal import Decimal

from app.config import settings
from app.database import SessionLocal
from app.demo import reset_demo_data
from app.models import Salon, SalonAvailability, Service, Staff, User
from app.models.user import UserRole
from app.security import hash_password

# 所有示例店主账号共用的开发密码
SAMPLE_OWNER_PASSWORD = "BloomBookSeed2026!"

WEEKDAY_HOURS = [
    (0, True, time(9), time(18)),
    (1, True, time(9), time(18)),
    (2, True, time(9), time(18)),
    (3, True, time(9), time(20)),
    (4, True, time(9), time(20)),
    (5, True, time(10), time(16)),
    (6, False, None, None),
]

SALONS = [
    {
        "owner_email": "owner.hair@bloombook.app",
        "owner_name": "Anna Becker",
        "name": "Hair Studio Berlin",
        "rating": "4.8",
        "review_num": 214,
        "category": "hair",
        "city": "Berlin",
        "address": "Kurfürstendamm 123, 10711 Berlin",
        "img_url": "https://images.unsplash.com/photo-1562322140-8baeececf3df?auto=format&fit=crop&w=1600&q=80",
        "description": "Professional hair design with premium colouring and treatment services.",
        "phone": "+49 30 555 1001",
        "capacity": 3,
        "services": [
            ("Haircut & Styling", "hair", "49.00", 60, "Wash, cut and blow-dry."),
            ("Balayage", "hair", "149.00", 150, "Hand-painted natural highlights."),
            ("Keratin Treatment", "hair", "119.00", 120, "Smoothing treatment for frizz-free hair."),
        ],
        "staff": [("Jonas Weber", "Senior Stylist"), ("Sofia Klein", "Colourist")],
    },
    {
        "owner_email": "owner.nails@bloombook.app",
        "owner_name": "Mia Schulz",
        "name": "Nail Art Munich",
        "rating": "4.6",
        "review_num": 98,
        "category": "nails",
        "city": "Munich",
        "address": "Maximilianstraße 45, 80539 München",
        "img_url": "https://images.unsplash.com/photo-1604654894610-df63bc536371?auto=format&fit=crop&w=1600&q=80",
        "description": "High-end nail care with the latest design trends.",
        "phone": "+49 89 555 2001",
        "capacity": 2,
        "services": [
            ("Classic Manicure", "nails", "29.00", 45, "Shape, cuticle care and polish."),
            ("Gel Nails", "nails", "45.00", 60, "Long-lasting gel colour."),
            ("Nail Art Design", "nails", "59.00", 75, "Custom hand-painted designs."),
        ],
        "staff": [("Lea Fischer", "Nail Artist")],
    },
    {
        "owner_email": "owner.massage@bloombook.app",
        "owner_name": "Paul Wagner",
        "name": "Zen Massage Frankfurt",
        "rating": "4.9",
        "review_num": 167,
        "category": "massage",
        "city": "Frankfurt",
        "address": "Schweizer Straße 78, 60594 Frankfurt",
        "img_url": "https://images.unsplash.com/photo-1544161515-4ab6ce6db874?auto=format&fit=crop&w=1600&q=80",
        "description": "Calm massage rooms with experienced professional therapists.",
        "phone": "+49 69 555 3001",
        "capacity": 2,
        "services": [
            ("Full Body Massage", "massage", "79.00", 60, "Relaxing Swedish-style massage."),
            ("Deep Tissue Massage", "massage", "89.00", 60, "Targets deep muscle tension."),
            ("Foot Reflexology", "massage", "49.00", 45, "Pressure-point foot therapy."),
        ],
        "staff": [("Elena Braun", "Massage Therapist"), ("Tim Hofmann", "Physiotherapist")],
    },
    {
        "owner_email": "owner.spa@bloombook.app",
        "owner_name": "Clara Neumann",
        "name": "Aqua Spa Hamburg",
        "rating": "4.7",
        "review_num": 143,
        "category": "spa",
        "city": "Hamburg",
        "address": "Jungfernstieg 21, 20354 Hamburg",
        "img_url": "https://images.unsplash.com/photo-1600334089648-b0d9d3028eb2?auto=format&fit=crop&w=1600&q=80",
        "description": "Premium spa centre for a fully relaxing experience.",
        "phone": "+49 40 555 4001",
        "capacity": 4,
        "services": [
            ("Hot Stone Therapy", "spa", "95.00", 75, "Warm basalt stones melt away tension."),
            ("Aromatherapy Treatment", "spa", "85.00", 60, "Essential oil massage and wrap."),
            ("Signature Facial", "spa", "75.00", 60, "Deep cleanse and hydration facial."),
        ],
        "staff": [("Nina Richter", "Spa Therapist"), ("Laura Wolf", "Esthetician")],
    },
    {
        "owner_email": "owner.barber@bloombook.app",
        "owner_name": "Max Schröder",
        "name": "Gentleman's Barber Cologne",
        "rating": "4.5",
        "review_num": 88,
        "category": "barber",
        "city": "Cologne",
        "address": "Hohe Straße 55, 50667 Köln",
        "img_url": "https://images.unsplash.com/photo-1585747860715-2ba37e788b70?auto=format&fit=crop&w=1600&q=80",
        "description": "Men's grooming blending tradition with modern style.",
        "phone": "+49 221 555 5001",
        "capacity": 3,
        "services": [
            ("Men's Haircut", "barber", "32.00", 30, "Classic or modern cut."),
            ("Beard Trim & Shape", "barber", "22.00", 30, "Precision beard shaping with hot towel."),
            ("Hot Towel Shave", "barber", "35.00", 45, "Traditional straight-razor shave."),
        ],
        "staff": [("Luca Meyer", "Barber"), ("David Koch", "Barber")],
    },
    {
        "owner_email": "owner.makeup@bloombook.app",
        "owner_name": "Emma Zimmermann",
        "name": "Makeup Artistry Berlin",
        "rating": "4.8",
        "review_num": 76,
        "category": "makeup",
        "city": "Berlin",
        "address": "Friedrichstraße 88, 10117 Berlin",
        "img_url": "https://images.unsplash.com/photo-1516975080664-ed2fc6a32937?auto=format&fit=crop&w=1600&q=80",
        "description": "Professional makeup artists creating flawless looks.",
        "phone": "+49 30 555 6001",
        "capacity": 2,
        "services": [
            ("Everyday Makeup", "makeup", "49.00", 45, "Natural, polished look."),
            ("Bridal Makeup", "makeup", "149.00", 90, "Trial-tested long-wear bridal look."),
            ("Evening Glam", "makeup", "69.00", 60, "Bold makeup for events."),
        ],
        "staff": [("Hannah Krüger", "Makeup Artist")],
    },
]


def seed_demo_admin(db) -> None:
    email = settings.demo_admin_email.strip().lower()
    if not email:
        return
    if db.query(User).filter(User.email == email).first():
        print(f"ℹ️  demo 账号 {email} 已存在，跳过")
        return
    user = User(email=email, password_hash="", name="", role=UserRole.admin.value)
    db.add(user)
    db.flush()
    db.add(Salon(name="", category="hair", city="Berlin", address="", owner_id=user.id))
    db.flush()
    db.refresh(user)
    reset_demo_data(db)  # 填充 demo 店铺、服务、员工、营业时间并提交
    print(f"✅ demo 账号 {email} 已创建")


def seed_sample_salon(db, data: dict) -> None:
    if db.query(User).filter(User.email == data["owner_email"]).first():
        print(f"ℹ️  {data['name']} 已存在，跳过")
        return

    owner = User(
        email=data["owner_email"],
        password_hash=hash_password(SAMPLE_OWNER_PASSWORD),
        name=data["owner_name"],
        role=UserRole.admin.value,
    )
    db.add(owner)
    db.flush()

    services = data["services"]
    salon = Salon(
        name=data["name"],
        rating=data["rating"],
        review_num=data["review_num"],
        category=data["category"],
        city=data["city"],
        address=data["address"],
        img_url=data["img_url"],
        description=data["description"],
        phone=data["phone"],
        email=data["owner_email"],
        capacity=data["capacity"],
        slot_interval_minutes=30,
        service_tags=sorted({category for _, category, *_ in services}),
        owner_id=owner.id,
    )
    db.add(salon)
    db.flush()

    db.add_all(
        Service(
            salon_id=salon.id,
            name=name,
            service_category=category,
            price=Decimal(price),
            duration_minutes=duration,
            description=description,
            active=True,
        )
        for name, category, price, duration, description in services
    )
    db.add_all(
        Staff(
            salon_id=salon.id,
            name=name,
            email=f"{name.split()[0].lower()}@{data['owner_email'].split('@')[1]}",
            role=role,
            is_active=True,
        )
        for name, role in data["staff"]
    )
    db.add_all(
        SalonAvailability(
            salon_id=salon.id,
            day_of_week=day,
            is_open=is_open,
            start_time=start,
            end_time=end,
        )
        for day, is_open, start, end in WEEKDAY_HOURS
    )
    db.commit()
    print(f"✅ {data['name']} ({data['owner_email']})")


def main() -> None:
    db = SessionLocal()
    try:
        seed_demo_admin(db)
        for data in SALONS:
            seed_sample_salon(db, data)
        print(f"\n示例店主账号密码: {SAMPLE_OWNER_PASSWORD}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
