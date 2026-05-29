"""Local speech-to-text using faster-whisper — free, runs on CPU."""

import asyncio
import tempfile
from functools import lru_cache
from pathlib import Path

from app.config import get_settings

settings = get_settings()

_whisper_model = None


def _get_whisper_model():
    """Lazy-load Whisper model (downloads once on first use)."""
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel

        _whisper_model = WhisperModel(
            settings.WHISPER_MODEL,
            device="cpu",
            compute_type="int8",
        )
    return _whisper_model


def _transcribe_file(path: str) -> str:
    model = _get_whisper_model()
    segments, _ = model.transcribe(path, beam_size=5)
    return " ".join(seg.text.strip() for seg in segments).strip()


async def transcribe_audio(audio_bytes: bytes, filename: str = "audio.webm") -> str:
    """Transcribe audio bytes locally — no cloud API needed."""
    suffix = Path(filename).suffix or ".webm"

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(audio_bytes)
        temp_path = tmp.name

    try:
        return await asyncio.to_thread(_transcribe_file, temp_path)
    finally:
        Path(temp_path).unlink(missing_ok=True)
