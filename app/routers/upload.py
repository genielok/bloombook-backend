from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.demo import is_demo_admin
from app.models import User
from app.schemas import ApiResponse, UploadResponse
from app.security import get_current_authenticated_user
from app.storage import save_upload

router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("", response_model=ApiResponse[UploadResponse])
async def upload_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_authenticated_user),
):
    if is_demo_admin(current_user):
        raise HTTPException(
            status_code=403,
            detail="Image uploads are disabled in demo mode",
        )

    url = await save_upload(file)
    return ApiResponse[UploadResponse](
        data=UploadResponse(url=url),
        message="File uploaded successfully",
    )
