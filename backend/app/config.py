"""Application configuration loaded from environment variables."""

import os
from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central settings for the AI chatbot backend."""

    # App
    APP_NAME: str = "AI Chatbot"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production-use-a-long-random-string"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # AI provider: "ollama" (local, heavy) | "groq" (cloud API, lightweight deploy)
    AI_PROVIDER: str = "ollama"

    # Database — set DATABASE_URL for cloud (e.g. SQLite or hosted MySQL)
    DATABASE_URL: str = ""
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "ai_chatbot"

    # Ollama — local only (https://ollama.com)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_CHAT_MODEL: str = "llama3.2"
    OLLAMA_EMBED_MODEL: str = "nomic-embed-text"
    OLLAMA_VISION_MODEL: str = "llava"

    # Groq — free cloud API for lightweight hosting (https://console.groq.com)
    GROQ_API_KEY: str = ""
    GROQ_CHAT_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_VISION_MODEL: str = "llama-3.2-11b-vision-preview"

    # Local Whisper STT (ollama mode only)
    WHISPER_MODEL: str = "base"

    # Chat context
    MAX_CONTEXT_MESSAGES: int = 10
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50

    # CORS — set to your deployed URL in production
    CORS_ORIGINS: str = "http://localhost:5500,http://127.0.0.1:5500,http://localhost:3000,http://127.0.0.1:8000"

    @property
    def database_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    @property
    def is_cloud_mode(self) -> bool:
        return self.AI_PROVIDER.lower() == "groq"

    @property
    def cors_origins_list(self) -> list[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        # Render automatically provides this URL
        render_url = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
        if render_url and render_url not in origins:
            origins.append(render_url)
        return origins

    class Config:
        env_file = os.path.join(os.path.dirname(__file__), "..", ".env")
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
