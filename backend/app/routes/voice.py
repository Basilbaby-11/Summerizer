"""Voice input/output routes."""

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.models.user import User
from app.services import voice_service
from app.utils.security import get_current_user

router = APIRouter(tags=["Voice"])


@router.post("/voice")
async def voice_chat(
    file: UploadFile = File(...),
    mode: str = Form(default="assistant"),
    speak: bool = Form(default=True),
    current_user: User = Depends(get_current_user),
):
    """Accept audio, transcribe, get AI response, optionally return TTS audio."""
    return await voice_service.process_voice_input(file, mode=mode, speak_response=speak)
