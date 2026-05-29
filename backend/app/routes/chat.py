"""Chat routes: streaming chat, history, and session management."""

import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas import ChatCreateRequest, ChatDetailResponse, ChatRequest, ChatResponse
from app.services import chat_service
from app.services.ai_service import ai_service
from app.utils.security import get_current_user

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("")
async def send_message(
    data: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stream AI response for a chat message."""
    chat = chat_service.get_or_create_chat(
        db, current_user, data.chat_id, data.mode, data.message
    )
    chat_service.save_message(db, chat.id, "user", data.message)
    context = chat_service.get_context_messages(db, chat.id)

    async def event_generator():
        full_response = ""
        try:
            async for token in ai_service.chat_stream(context, data.mode):
                full_response += token
                yield f"data: {json.dumps({'token': token, 'chat_id': chat.id})}\n\n"
        except ConnectionError as exc:
            yield f"data: {json.dumps({'error': str(exc), 'chat_id': chat.id})}\n\n"
            return
        except Exception as exc:
            yield f"data: {json.dumps({'error': str(exc), 'chat_id': chat.id})}\n\n"
            return

        # Use a fresh session to persist the assistant message after streaming
        from app.database import SessionLocal
        save_db = SessionLocal()
        try:
            chat_service.save_message(save_db, chat.id, "assistant", full_response)
        finally:
            save_db.close()

        yield f"data: {json.dumps({'done': True, 'chat_id': chat.id})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/sessions", response_model=list[ChatResponse])
def list_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return chat_service.list_chats(db, current_user)


@router.post("/sessions", response_model=ChatResponse)
def create_session(
    data: ChatCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = chat_service.create_chat(db, current_user, data)
    return ChatResponse.model_validate(chat)


@router.get("/sessions/{chat_id}", response_model=ChatDetailResponse)
def get_session(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return chat_service.get_chat(db, current_user, chat_id)


@router.delete("/sessions/{chat_id}")
def delete_session(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat_service.delete_chat(db, current_user, chat_id)
    return {"message": "Chat deleted"}


@router.post("/sessions/{chat_id}/clear")
def clear_session(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat_service.clear_chat_messages(db, current_user, chat_id)
    return {"message": "Chat cleared"}
