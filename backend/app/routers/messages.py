"""
messages.py — GET /api/{user_id}/conversations/{conversation_id}/messages endpoint.

Returns full ordered message history for a conversation.
Used by the frontend on page load to populate the chat UI.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from app.database import AsyncSessionAdapter, get_session
from app.dependencies import get_current_user
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.schemas.chat import MessageHistoryResponse, MessageItemResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/{user_id}/conversations",
    tags=["Chat"],
)
async def get_user_conversation(
    user_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSessionAdapter = Depends(get_session),
):
    """
    Return the user's current conversation (if any).
    Returns { conversation_id } or 404 if no conversation exists yet.
    """
    if current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    result = await session.execute(
        select(Conversation).where(Conversation.user_id == user_id)
    )
    conv = result.scalars().first()
    if conv is None:
        raise HTTPException(status_code=404, detail="No conversation found.")

    return {"conversation_id": conv.id}


@router.get(
    "/{user_id}/conversations/{conversation_id}/messages",
    response_model=MessageHistoryResponse,
    tags=["Chat"],
)
async def get_conversation_messages(
    user_id: str,
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSessionAdapter = Depends(get_session),
) -> MessageHistoryResponse:
    """
    Return all messages in a conversation in chronological order.

    Security: Verifies the conversation belongs to the authenticated user.
    """
    # --- user_id mismatch ---
    if current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    # --- Verify conversation ownership ---
    conv = await session.get(Conversation, conversation_id)
    if conv is None or conv.user_id != user_id:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    # --- Fetch messages ordered by creation time ---
    result = await session.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    messages = list(result.scalars().all())

    logger.info(
        "Fetched %d messages user_id=%s conv_id=%s",
        len(messages),
        user_id,
        conversation_id,
    )

    return MessageHistoryResponse(
        conversation_id=conversation_id,
        messages=[
            MessageItemResponse(
                message_id=m.id,
                role=m.role,  # type: ignore[arg-type]
                content=m.content,
                created_at=m.created_at,
            )
            for m in messages
        ],
    )
