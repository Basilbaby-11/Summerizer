"""Groq backend — free cloud API, ideal for lightweight hosting (Render, Railway, etc.)."""

import base64
import io
from typing import AsyncGenerator

from groq import AsyncGroq

from app.config import get_settings
from app.services.providers.base import MODE_PROMPTS

settings = get_settings()

GROQ_HELP = "Set GROQ_API_KEY in .env — free key at https://console.groq.com/keys"


class GroqProvider:
    """Uses Groq free API — no local model downloads on your server."""

    def __init__(self) -> None:
        self._client: AsyncGroq | None = None

    @property
    def client(self) -> AsyncGroq:
        if self._client is None:
            if not settings.GROQ_API_KEY:
                raise ValueError(GROQ_HELP)
            self._client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        return self._client

    def get_system_prompt(self, mode: str) -> str:
        return MODE_PROMPTS.get(mode, MODE_PROMPTS["assistant"])

    async def check_connection(self) -> dict:
        try:
            self.client  # validate key exists
            return {
                "ok": True,
                "provider": "groq",
                "model": settings.GROQ_CHAT_MODEL,
                "help": "Free cloud AI — no local models needed",
            }
        except Exception as exc:
            return {"ok": False, "provider": "groq", "error": str(exc), "help": GROQ_HELP}

    async def chat_stream(
        self, messages: list[dict[str, str]], mode: str = "assistant"
    ) -> AsyncGenerator[str, None]:
        api_messages = [{"role": "system", "content": self.get_system_prompt(mode)}]
        for msg in messages:
            if msg["role"] in ("user", "assistant"):
                api_messages.append({"role": msg["role"], "content": msg["content"]})

        stream = await self.client.chat.completions.create(
            model=settings.GROQ_CHAT_MODEL,
            messages=api_messages,
            stream=True,
            temperature=0.7,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta

    async def chat_complete(
        self, messages: list[dict[str, str]], mode: str = "assistant"
    ) -> str:
        parts: list[str] = []
        async for token in self.chat_stream(messages, mode):
            parts.append(token)
        return "".join(parts)

    async def get_embeddings(
        self, texts: list[str], task_type: str = "retrieval_document"
    ) -> list[list[float]]:
        """Embeddings via Ollama only (cloud/Render uses BM25 for PDF search)."""
        raise NotImplementedError("Embeddings are only used in local Ollama mode.")

    async def describe_image(self, image_bytes: bytes, ocr_text: str = "") -> str:
        b64 = base64.b64encode(image_bytes).decode("utf-8")
        prompt = "Describe and summarize this image in detail."
        if ocr_text.strip():
            prompt += f"\n\nOCR text:\n{ocr_text}"

        try:
            response = await self.client.chat.completions.create(
                model=settings.GROQ_VISION_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
                            },
                        ],
                    }
                ],
                max_tokens=1024,
            )
            return response.choices[0].message.content or "Unable to describe image."
        except Exception:
            fallback = f"Describe this image from OCR text:\n{ocr_text or 'No text detected.'}"
            return await self.chat_complete([{"role": "user", "content": fallback}])

    async def transcribe_audio(self, audio_bytes: bytes, filename: str = "audio.webm") -> str:
        audio_file = io.BytesIO(audio_bytes)
        audio_file.name = filename
        response = await self.client.audio.transcriptions.create(
            model="whisper-large-v3",
            file=audio_file,
        )
        return response.text.strip()
