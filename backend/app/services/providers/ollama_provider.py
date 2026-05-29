"""Ollama backend — 100% free, runs on your machine or a VPS."""

import asyncio
import base64
import json
from typing import AsyncGenerator

import httpx

from app.config import get_settings
from app.services.providers.base import MODE_PROMPTS

settings = get_settings()

OLLAMA_HELP = (
    "Ollama is not running. Install from https://ollama.com then run:\n"
    "  ollama serve\n"
    "  ollama pull llama3.2\n"
    "  ollama pull nomic-embed-text"
)


class OllamaProvider:
    def __init__(self) -> None:
        self.base_url = settings.OLLAMA_BASE_URL.rstrip("/")

    def get_system_prompt(self, mode: str) -> str:
        return MODE_PROMPTS.get(mode, MODE_PROMPTS["assistant"])

    async def check_connection(self) -> dict:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                models = [m["name"] for m in resp.json().get("models", [])]
                return {"ok": True, "provider": "ollama", "models": models}
        except Exception as exc:
            return {"ok": False, "provider": "ollama", "error": str(exc), "help": OLLAMA_HELP}

    async def chat_stream(
        self, messages: list[dict[str, str]], mode: str = "assistant"
    ) -> AsyncGenerator[str, None]:
        ollama_messages = [{"role": "system", "content": self.get_system_prompt(mode)}]
        for msg in messages:
            if msg["role"] in ("user", "assistant"):
                ollama_messages.append({"role": msg["role"], "content": msg["content"]})

        async with httpx.AsyncClient(timeout=300.0) as client:
            try:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/api/chat",
                    json={
                        "model": settings.OLLAMA_CHAT_MODEL,
                        "messages": ollama_messages,
                        "stream": True,
                    },
                ) as response:
                    if response.status_code == 404:
                        raise ValueError(
                            f"Model '{settings.OLLAMA_CHAT_MODEL}' not found. "
                            f"Run: ollama pull {settings.OLLAMA_CHAT_MODEL}"
                        )
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.strip():
                            continue
                        data = json.loads(line)
                        token = data.get("message", {}).get("content", "")
                        if token:
                            yield token
            except httpx.ConnectError as exc:
                raise ConnectionError(OLLAMA_HELP) from exc

    async def chat_complete(
        self, messages: list[dict[str, str]], mode: str = "assistant"
    ) -> str:
        parts: list[str] = []
        async for token in self.chat_stream(messages, mode):
            parts.append(token)
        return "".join(parts)

    async def _embed_one(self, text: str) -> list[float]:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{self.base_url}/api/embeddings",
                json={"model": settings.OLLAMA_EMBED_MODEL, "prompt": text},
            )
            resp.raise_for_status()
            return resp.json()["embedding"]

    async def get_embeddings(
        self, texts: list[str], task_type: str = "retrieval_document"
    ) -> list[list[float]]:
        semaphore = asyncio.Semaphore(4)

        async def embed(text: str) -> list[float]:
            async with semaphore:
                return await self._embed_one(text)

        return await asyncio.gather(*[embed(t) for t in texts])

    async def describe_image(self, image_bytes: bytes, ocr_text: str = "") -> str:
        b64 = base64.b64encode(image_bytes).decode("utf-8")
        prompt = "Describe and summarize this image in detail."
        if ocr_text.strip():
            prompt += f"\n\nOCR text:\n{ocr_text}"

        try:
            async with httpx.AsyncClient(timeout=300.0) as client:
                resp = await client.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": settings.OLLAMA_VISION_MODEL,
                        "messages": [{"role": "user", "content": prompt, "images": [b64]}],
                        "stream": False,
                    },
                )
                resp.raise_for_status()
                content = resp.json().get("message", {}).get("content", "")
                if content:
                    return content
        except Exception:
            pass

        fallback = f"Describe this image based on OCR text:\n{ocr_text or 'No text detected.'}"
        return await self.chat_complete([{"role": "user", "content": fallback}], mode="assistant")

    async def transcribe_audio(self, audio_bytes: bytes, filename: str = "audio.webm") -> str:
        from app.services import whisper_service

        return await whisper_service.transcribe_audio(audio_bytes, filename)
