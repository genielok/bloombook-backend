import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.demo import reset_demo_data
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/internal", tags=["internal"])


@router.post("/demo/reset", response_model=ApiResponse[None])
def reset_demo(
    reset_key: Annotated[str | None, Header(alias="X-Demo-Reset-Key")] = None,
    db: Session = Depends(get_db),
):
    configured_key = settings.demo_reset_key.strip()
    if not configured_key:
        raise HTTPException(status_code=404, detail="Not found")
    if reset_key is None or not secrets.compare_digest(reset_key, configured_key):
        raise HTTPException(status_code=401, detail="Invalid demo reset key")

    try:
        reset_demo_data(db)
    except LookupError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception:
        db.rollback()
        raise

    return ApiResponse[None](message="Demo data reset successfully")
