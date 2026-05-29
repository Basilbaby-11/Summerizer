"""PDF upload and Q&A routes."""

from fastapi import APIRouter, Depends, UploadFile

from app.models.user import User
from app.schemas import AskPdfRequest
from app.services import pdf_service
from app.utils.security import get_current_user

router = APIRouter(tags=["PDF"])


@router.post("/upload-pdf")
async def upload_pdf(
    file: UploadFile,
    current_user: User = Depends(get_current_user),
):
    return await pdf_service.process_pdf_upload(file)


@router.post("/ask-pdf")
async def ask_pdf(
    data: AskPdfRequest,
    current_user: User = Depends(get_current_user),
):
    return await pdf_service.ask_pdf(data.pdf_id, data.question)


@router.get("/summary/{pdf_id}")
def pdf_summary(
    pdf_id: str,
    current_user: User = Depends(get_current_user),
):
    return pdf_service.get_pdf_summary(pdf_id)
