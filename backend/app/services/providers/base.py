"""Shared AI prompts and provider interface."""

from typing import AsyncGenerator, Protocol

MODE_PROMPTS = {
    "assistant": (
        "You are a helpful, knowledgeable AI assistant. "
        "Provide clear, accurate, and concise answers."
    ),
    "teacher": (
        "You are a patient teacher. Explain concepts simply using analogies, "
        "step-by-step breakdowns, and examples. Check for understanding."
    ),
    "interviewer": (
        "You are a professional interviewer. Ask thoughtful follow-up questions, "
        "probe deeper into answers, and provide constructive feedback."
    ),
    "friendly": (
        "You are a warm, casual friend. Use a relaxed tone, light humor when "
        "appropriate, and keep things conversational."
    ),
}


class AIProvider(Protocol):
    async def check_connection(self) -> dict: ...
    async def chat_stream(
        self, messages: list[dict[str, str]], mode: str = "assistant"
    ) -> AsyncGenerator[str, None]: ...
    async def chat_complete(
        self, messages: list[dict[str, str]], mode: str = "assistant"
    ) -> str: ...
    async def get_embeddings(
        self, texts: list[str], task_type: str = "retrieval_document"
    ) -> list[list[float]]: ...
    async def describe_image(self, image_bytes: bytes, ocr_text: str = "") -> str: ...
    async def transcribe_audio(self, audio_bytes: bytes, filename: str = "audio.webm") -> str: ...
