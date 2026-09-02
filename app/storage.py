import io
import logging
import re
import uuid
from pathlib import Path
from urllib.parse import unquote, urlparse

from fastapi import HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from app.config import settings

logger = logging.getLogger(__name__)

ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
}


async def save_upload(file: UploadFile, subdir: str = "") -> str:
    """Validate and persist an image, returning its public URL."""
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

    backend = settings.storage_backend.strip().lower()
    if backend == "cloudinary":
        return await run_in_threadpool(
            _upload_to_cloudinary,
            content,
            subdir,
        )
    if backend != "local":
        raise HTTPException(status_code=500, detail="Invalid storage backend")

    return _save_locally(content, ext, subdir)


def _save_locally(content: bytes, ext: str, subdir: str) -> str:
    target_dir = (
        Path(settings.upload_dir) / subdir
        if subdir
        else Path(settings.upload_dir)
    )
    target_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid.uuid4().hex}{ext}"
    (target_dir / filename).write_bytes(content)

    prefix = f"{subdir}/" if subdir else ""
    return f"/uploads/{prefix}{filename}"


def _cloudinary_uploader():
    missing = [
        name
        for name, value in (
            ("CLOUDINARY_CLOUD_NAME", settings.cloudinary_cloud_name),
            ("CLOUDINARY_API_KEY", settings.cloudinary_api_key),
            ("CLOUDINARY_API_SECRET", settings.cloudinary_api_secret),
        )
        if not value
    ]
    if missing:
        logger.error("Missing Cloudinary configuration: %s", ", ".join(missing))
        raise HTTPException(
            status_code=503,
            detail="Image storage is not configured",
        )

    try:
        import cloudinary
        import cloudinary.uploader
    except ImportError as exc:
        logger.exception("Cloudinary SDK is not installed")
        raise HTTPException(
            status_code=503,
            detail="Image storage is unavailable",
        ) from exc

    cloudinary.config(
        cloud_name=settings.cloudinary_cloud_name,
        api_key=settings.cloudinary_api_key,
        api_secret=settings.cloudinary_api_secret,
        secure=True,
    )
    return cloudinary.uploader


def _cloudinary_folder(subdir: str) -> str:
    parts = [settings.cloudinary_folder.strip("/")]
    if subdir:
        parts.append(subdir.strip("/"))
    return "/".join(part for part in parts if part)


def _upload_to_cloudinary(content: bytes, subdir: str) -> str:
    uploader = _cloudinary_uploader()
    options: dict[str, object] = {
        "public_id": uuid.uuid4().hex,
        "resource_type": "image",
        "overwrite": False,
    }
    folder = _cloudinary_folder(subdir)
    if folder:
        options["folder"] = folder

    try:
        result = uploader.upload(io.BytesIO(content), **options)
    except Exception as exc:
        logger.exception("Cloudinary image upload failed")
        raise HTTPException(status_code=502, detail="Image upload failed") from exc

    secure_url = result.get("secure_url")
    if not isinstance(secure_url, str) or not secure_url.startswith("https://"):
        logger.error("Cloudinary upload returned no secure URL")
        raise HTTPException(status_code=502, detail="Image upload failed")
    return secure_url


def delete_upload(url: str | None) -> None:
    """Best-effort removal of an image managed by the configured backend."""
    if not url:
        return

    if url.startswith("/uploads/"):
        relative_path = Path(url).relative_to("/uploads")
        (Path(settings.upload_dir) / relative_path).unlink(missing_ok=True)
        return

    if settings.storage_backend.strip().lower() != "cloudinary":
        return

    public_id = _cloudinary_public_id(url)
    if public_id is None:
        return

    try:
        _cloudinary_uploader().destroy(
            public_id,
            resource_type="image",
            invalidate=True,
        )
    except Exception:
        logger.exception("Cloudinary image deletion failed for %s", public_id)


def _cloudinary_public_id(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != "res.cloudinary.com":
        return None

    match = re.search(r"/image/upload/(?:v\d+/)?(.+)\.[^./]+$", parsed.path)
    return unquote(match.group(1)) if match else None
