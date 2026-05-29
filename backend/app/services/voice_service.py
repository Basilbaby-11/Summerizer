"""Voice processing — uses AI provider for STT + free Edge TTS."""

import base64
import io

import edge_tts
from fastapi import HTTPException, UploadFile, status

from app.services.ai_service import ai_service


async def text_to_speech(text: str, voice: str = "en-US-AriaNeural") -> bytes:
    communicate = edge_tts.Communicate(text, voice)
    audio_buffer = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_buffer.write(chunk["data"])
    return audio_buffer.getvalue()


async def process_voice_input(
    audio_file: UploadFile,
    mode: str = "assistant",
    speak_response: bool = True,
) -> dict:
    audio_bytes = await audio_file.read()
    if not audio_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty audio file")

    filename = audio_file.filename or "audio.webm"

    try:
        transcript = await ai_service.transcribe_audio(audio_bytes, filename)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Speech transcription failed: {exc}",
        ) from exc

    if not transcript.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Could not transcribe audio")

    try:
        response_text = await ai_service.chat_complete(
            [{"role": "user", "content": transcript}], mode=mode
        )
    except (ConnectionError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    audio_base64 = None
    if speak_response and response_text.strip():
        try:
            audio_data = await text_to_speech(response_text[:2000])
            audio_base64 = base64.b64encode(audio_data).decode("utf-8")
        except Exception:
            audio_base64 = None

    return {"transcript": transcript, "response": response_text, "audio_base64": audio_base64}
