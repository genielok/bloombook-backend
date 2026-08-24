"""数据库种子数据脚本"""
import uuid
from app.database import engine, SessionLocal
from app.models import Base, Salon

# 创建表
Base.metadata.create_all(bind=engine)

# Sample data
salons_data = [
    {
        "name": "Hair Studio Berlin",
        "rating": "4.8",
        "category": "hair",
        "city": "Berlin",
        "address": "123 Kurfürstendamm, Charlottenburg",
        "services": ["Haircut", "Hair Coloring", "Hair Treatment"],
        "img_url": "https://images.pexels.com/photos/3807517/pexels-photo-3807517.jpeg?auto=compress&cs=tinysrgb&w=500&h=400&fit=crop",
        "description": "Professional hair design with premium coloring and treatment services",
    },
    {
        "name": "Nail Art Munich",
        "rating": "4.6",
        "category": "nails",
        "city": "Munich",
        "address": "456 Maximilianstraße, Altstadt",
        "services": ["Manicure", "Nail Art", "Gel Nails"],
        "img_url": "https://images.pexels.com/photos/3325517/pexels-photo-3325517.jpeg?auto=compress&cs=tinysrgb&w=500&h=400&fit=crop",
        "description": "High-end nail care center with latest design trends",
    },
    {
        "name": "Zen Massage Frankfurt",
        "rating": "4.9",
        "category": "massage",
        "city": "Frankfurt",
        "address": "789 Main Street, Sachsenhausen",
        "services": ["Full Body Massage", "Foot Reflexology", "Deep Tissue"],
        "img_url": "https://images.pexels.com/photos/3807517/pexels-photo-3807517.jpeg?auto=compress&cs=tinysrgb&w=500&h=400&fit=crop",
        "description": "Comfortable massage environment with professional therapists",
    },
    {
        "name": "Aqua Spa Hamburg",
        "rating": "4.7",
        "category": "spa",
        "city": "Hamburg",
        "address": "321 Jungfernstieg, Altstadt",
        "services": ["Essential Oil Treatment", "Hot Stone Therapy", "Facial Care"],
        "img_url": "https://images.pexels.com/photos/3807517/pexels-photo-3807517.jpeg?auto=compress&cs=tinysrgb&w=500&h=400&fit=crop",
        "description": "Premium spa center offering ultimate relaxation experience",
    },
    {
        "name": "Gentleman's Barber Cologne",
        "rating": "4.5",
        "category": "barber",
        "city": "Cologne",
        "address": "555 Hohe Straße, Altstadt",
        "services": ["Haircut", "Beard Trimming", "Skincare"],
        "img_url": "https://images.pexels.com/photos/3808517/pexels-photo-3808517.jpeg?auto=compress&cs=tinysrgb&w=500&h=400&fit=crop",
        "description": "Professional men's grooming shop blending tradition with modernity",
    },
    {
        "name": "Makeup Artistry Stuttgart",
        "rating": "4.8",
        "category": "makeup",
        "city": "Stuttgart",
        "address": "888 Königstraße, Mitte",
        "services": ["Makeup", "Bridal Makeup", "Stage Makeup"],
        "img_url": "https://images.pexels.com/photos/3325517/pexels-photo-3325517.jpeg?auto=compress&cs=tinysrgb&w=500&h=400&fit=crop",
        "description": "Professional makeup artists creating flawless looks",
    },
]

db = SessionLocal()

try:
    # 检查是否已有数据
    existing = db.query(Salon).count()
    if existing == 0:
        for data in salons_data:
            salon = Salon(
                id=str(uuid.uuid4()),
                **data
            )
            db.add(salon)
        db.commit()
        print(f"✅ 成功插入 {len(salons_data)} 条数据")
    else:
        print(f"ℹ️ 数据库已有 {existing} 条数据，跳过插入")
finally:
    db.close()
