from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import app.models
from app.config import settings
from app.database import Base, engine
from app.routers import booking, internal, salons, upload, user
from app.routers.admin import salons as admin_salons
from app.routers.admin import user as admin_user
from app.routers.admin import booking as admin_booking
from app.routers.admin import dashboard as admin_dashboard
from app.routers.admin import services as admin_services
from app.routers.admin import staff as admin_staff

# Base.metadata.create_all(bind=engine)

if settings.storage_backend.strip().lower() == "local":
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)

app = FastAPI(title="BloomBook API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if settings.storage_backend.strip().lower() == "local":
    app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")


@app.get("/api/health")
def health_check():
    return {"status": "API status ok"}


app.include_router(salons.router, prefix="/api")
app.include_router(booking.router, prefix="/api")
app.include_router(user.router, prefix="/api")
app.include_router(upload.router, prefix="/api")
app.include_router(internal.router, prefix="/api")

app.include_router(admin_salons.router, prefix="/api")
app.include_router(admin_user.router, prefix="/api")
app.include_router(admin_booking.router, prefix="/api")
app.include_router(admin_dashboard.router, prefix="/api")
app.include_router(admin_services.router, prefix="/api")
app.include_router(admin_staff.router, prefix="/api")
