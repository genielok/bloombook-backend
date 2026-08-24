import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.config import settings

ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
}


async def save_upload(file: UploadFile, subdir: str = "") -> str:
    """Validate and persist an uploaded image, returning its public /uploads URL."""
    ext = ALLOWED_IMAGE_TYPES.get(file.content_type)
    if ext is None:
        raise HTTPException(status_code=415, detail="Unsupported image type")

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    content = await file.read()
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Image exceeds {settings.max_upload_size_mb}MB limit",
        )

    target_dir = Path(settings.upload_dir) / subdir if subdir else Path(settings.upload_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid.uuid4().hex}{ext}"
    (target_dir / filename).write_bytes(content)

    prefix = f"{subdir}/" if subdir else ""
    return f"/uploads/{prefix}{filename}"


def delete_upload(url: str | None) -> None:
    """Best-effort removal of a previously saved /uploads file."""
    if not url or not url.startswith("/uploads/"):
        return

    relative_path = Path(url).relative_to("/uploads")
    (Path(settings.upload_dir) / relative_path).unlink(missing_ok=True)
