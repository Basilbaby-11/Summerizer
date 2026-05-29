"""AI service facade — routes to Ollama (local) or Groq (cloud) based on config."""

from typing import AsyncGenerator

from app.config import get_settings
from app.services.providers.groq_provider import GroqProvider
from app.services.providers.ollama_provider import OllamaProvider

settings = get_settings()


def _create_provider():
    if settings.AI_PROVIDER.lower() == "groq":
        return GroqProvider()
    return OllamaProvider()


class AIService:
    """Unified AI interface used by all routes."""

    def __init__(self) -> None:
        self._provider = _create_provider()

    @property
    def provider_name(self) -> str:
        return settings.AI_PROVIDER

    async def check_connection(self) -> dict:
        return await self._provider.check_connection()

    async def chat_stream(
        self, messages: list[dict[str, str]], mode: str = "assistant"
    ) -> AsyncGenerator[str, None]:
        async for token in self._provider.chat_stream(messages, mode):
            yield token

    async def chat_complete(
        self, messages: list[dict[str, str]], mode: str = "assistant"
    ) -> str:
        return await self._provider.chat_complete(messages, mode)

    async def get_embeddings(
        self, texts: list[str], task_type: str = "retrieval_document"
    ) -> list[list[float]]:
        return await self._provider.get_embeddings(texts, task_type)

    async def describe_image(self, image_bytes: bytes, ocr_text: str = "") -> str:
        return await self._provider.describe_image(image_bytes, ocr_text)

    async def transcribe_audio(self, audio_bytes: bytes, filename: str = "audio.webm") -> str:
        return await self._provider.transcribe_audio(audio_bytes, filename)


ai_service = AIService()
