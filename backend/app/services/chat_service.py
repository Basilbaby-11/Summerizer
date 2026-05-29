"""Chat history and message management."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.chat import Chat
from app.models.message import Message
from app.models.user import User
from app.schemas import ChatCreateRequest, ChatDetailResponse, ChatResponse, MessageResponse

settings = get_settings()


def create_chat(db: Session, user: User, data: ChatCreateRequest) -> Chat:
    chat = Chat(user_id=user.id, title=data.title, mode=data.mode)
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return chat


def list_chats(db: Session, user: User) -> list[ChatResponse]:
    chats = (
        db.query(Chat)
        .filter(Chat.user_id == user.id)
        .order_by(Chat.updated_at.desc())
        .all()
    )
    return [ChatResponse.model_validate(c) for c in chats]


def get_chat(db: Session, user: User, chat_id: int) -> ChatDetailResponse:
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == user.id).first()
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")

    return ChatDetailResponse(
        id=chat.id,
        title=chat.title,
        mode=chat.mode,
        messages=[MessageResponse.model_validate(m) for m in chat.messages],
        created_at=chat.created_at,
        updated_at=chat.updated_at,
    )


def delete_chat(db: Session, user: User, chat_id: int) -> None:
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == user.id).first()
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    db.delete(chat)
    db.commit()


def clear_chat_messages(db: Session, user: User, chat_id: int) -> None:
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == user.id).first()
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    db.query(Message).filter(Message.chat_id == chat_id).delete()
    db.commit()


def get_or_create_chat(
    db: Session,
    user: User,
    chat_id: int | None,
    mode: str,
    first_message: str,
) -> Chat:
    """Return existing chat or create a new one."""
    if chat_id:
        chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == user.id).first()
        if not chat:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
        chat.mode = mode
        return chat

    title = first_message[:50] + ("..." if len(first_message) > 50 else "")
    chat = Chat(user_id=user.id, title=title, mode=mode)
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return chat


def get_context_messages(db: Session, chat_id: int) -> list[dict[str, str]]:
    """Load the last N messages for conversation context."""
    messages = (
        db.query(Message)
        .filter(Message.chat_id == chat_id)
        .order_by(Message.created_at.desc())
        .limit(settings.MAX_CONTEXT_MESSAGES)
        .all()
    )
    messages.reverse()
    return [{"role": m.role, "content": m.content} for m in messages]


def save_message(db: Session, chat_id: int, role: str, content: str) -> Message:
    msg = Message(chat_id=chat_id, role=role, content=content)
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg
