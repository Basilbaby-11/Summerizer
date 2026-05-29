"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from pathlib import Path

from app.config import get_settings
from app.database import Base, engine
from app.routes import auth, chat, image, pdf, voice

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create database tables on startup."""
    db_url = settings.database_url
    if db_url.startswith("sqlite"):
        Path(db_url.replace("sqlite:///", "")).parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="AI Chatbot with PDF, Image, and Voice support",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(auth.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(pdf.router, prefix="/api")
app.include_router(image.router, prefix="/api")
app.include_router(voice.router, prefix="/api")

# Serve frontend static files
_frontend_env = os.getenv("FRONTEND_DIR", "")
frontend_dir = Path(_frontend_env) if _frontend_env else Path(__file__).resolve().parent.parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")


@app.get("/api/health")
async def health_check():
    from app.services.ai_service import ai_service

    ollama = await ai_service.check_connection()
    return {
        "status": "ok" if ollama["ok"] else "degraded",
        "app": settings.APP_NAME,
        "ai_provider": settings.AI_PROVIDER,
        "ai": ollama,
    }
