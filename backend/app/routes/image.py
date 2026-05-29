"""Image upload and analysis routes."""

from fastapi import APIRouter, Depends, UploadFile

from app.models.user import User
from app.services import image_service
from app.utils.security import get_current_user

router = APIRouter(tags=["Image"])


@router.post("/upload-image")
async def upload_image(
    file: UploadFile,
    current_user: User = Depends(get_current_user),
):
    return await image_service.process_image_upload(file)
