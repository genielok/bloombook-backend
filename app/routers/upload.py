from fastapi import APIRouter, Depends, File, UploadFile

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
    url = await save_upload(file)
    return ApiResponse[UploadResponse](
        data=UploadResponse(url=url),
        message="File uploaded successfully",
    )
