"""
chat.py — POST /api/{user_id}/chat endpoint.

Security flow (all before any AI or DB work):
  1. Bearer token verified → current_user returned (401 if invalid)
  2. JWT user_id == path user_id (403 if mismatch)
  3. Message validated (400/422 via Pydantic)
  4. Conversation loaded/created
  5. History fetched
  6. Agent invoked with user_id + session_token injected server-side
  7. Both messages persisted atomically
  8. ChatResponse returned
"""
import asyncio
import logging
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select, update as sa_update
from sqlmodel import Session

from app.agents import runner as _agent_runner
from app.database import AsyncSessionAdapter, get_session
from app.dependencies import get_current_user
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse

UTC = timezone.utc

logger = logging.getLogger(__name__)

router = APIRouter()


# ---------------------------------------------------------------------------
# Dependency: extract raw session token (needed to pass to MCP subprocess)
# ---------------------------------------------------------------------------

async def _get_token(authorization: str = Header(None)) -> str:
    """Extract the raw Bearer token from the Authorization header."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated.")
    return authorization.removeprefix("Bearer ")


# ---------------------------------------------------------------------------
# Service helpers
# ---------------------------------------------------------------------------

async def _get_or_create_conversation(
    session: AsyncSessionAdapter,
    user_id: str,
) -> Conversation:
    """Return the user's conversation, creating one if it doesn't exist."""
    result = await session.execute(
        select(Conversation).where(Conversation.user_id == user_id)
    )
    conv = result.scalars().first()
    if conv is None:
        conv = Conversation(user_id=user_id)
        session.add(conv)
        await session.commit()
        await session.refresh(conv)
        logger.info("Created conversation for user_id=%s conv_id=%s", user_id, conv.id)
    return conv


async def _get_messages(
    session: AsyncSessionAdapter,
    conversation_id: str,
) -> list[Message]:
    """Return all messages ordered by creation time (oldest first)."""
    result = await session.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    return list(result.scalars().all())


async def _persist_turn(
    session: AsyncSessionAdapter,
    conversation_id: str,
    user_text: str,
    assistant_text: str,
) -> Message:
    """
    Persist both user and assistant messages in a single commit.
    Uses AsyncSessionAdapter pattern (pg8000 sync wrapper).
    If commit fails, the session context manager rolls back automatically.
    """
    now = datetime.now(UTC)
    user_msg = Message(
        conversation_id=conversation_id,
        role="user",
        content=user_text,
        created_at=now,
    )
    assistant_msg = Message(
        conversation_id=conversation_id,
        role="assistant",
        content=assistant_text,
        created_at=now,
    )
    session.add(user_msg)
    session.add(assistant_msg)
    # Update conversation.updated_at in same commit
    await session.execute(
        sa_update(Conversation)
        .where(Conversation.id == conversation_id)
        .values(updated_at=now)
    )
    await session.commit()
    await session.refresh(assistant_msg)
    return assistant_msg


# ---------------------------------------------------------------------------
# Chat endpoint
# ---------------------------------------------------------------------------

@router.post("/{user_id}/chat", response_model=ChatResponse, tags=["Chat"])
async def post_chat(
    user_id: str,
    body: ChatRequest,
    current_user: User = Depends(get_current_user),
    token: str = Depends(_get_token),
    session: AsyncSessionAdapter = Depends(get_session),
) -> ChatResponse:
    """
    Send a natural language message and receive an AI assistant reply.

    Security: JWT token verified before any AI or database processing.
    user_id is always sourced from the verified session, never from message content.
    """
    start = time.monotonic()

    # --- Security: user_id mismatch check ---
    if current_user.id != user_id:
        raise HTTPException(
            status_code=403,
            detail="Access denied: user_id does not match authenticated user.",
        )

    # --- Load or create conversation ---
    try:
        conversation = await _get_or_create_conversation(session, user_id)
    except Exception as exc:
        logger.error("Conversation lookup failed user_id=%s: %s", user_id, exc, exc_info=True)
        raise HTTPException(status_code=500, detail="Something went wrong. Please try again.")

    # --- Fetch message history ---
    try:
        history_msgs = await _get_messages(session, conversation.id)
        history = [{"role": m.role, "content": m.content} for m in history_msgs]
    except Exception as exc:
        logger.error("History fetch failed conv_id=%s: %s", conversation.id, exc, exc_info=True)
        raise HTTPException(status_code=500, detail="Something went wrong. Please try again.")

    # --- Run AI agent ---
    try:
        assistant_reply = await _agent_runner.run_agent(
            user_id=user_id,
            session_token=token,
            history=history,
            new_message=body.message,
        )
    except asyncio.TimeoutError:
        logger.warning("Agent timeout user_id=%s conv_id=%s", user_id, conversation.id)
        raise HTTPException(
            status_code=504,
            detail="The assistant took too long to respond. Please try again.",
        )
    except Exception as exc:
        logger.error("Agent failed user_id=%s: %s", user_id, exc, exc_info=True)
        # Still return a graceful reply rather than exposing the error
        assistant_reply = "I'm having trouble processing your request right now. Please try again."

    # --- Persist both messages atomically ---
    try:
        assistant_msg = await _persist_turn(
            session,
            conversation.id,
            body.message,
            assistant_reply,
        )
    except Exception as exc:
        logger.error(
            "Message persistence failed user_id=%s conv_id=%s: %s",
            user_id,
            conversation.id,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=500,
            detail="Something went wrong saving your message. Please try again.",
        )

    duration_ms = int((time.monotonic() - start) * 1000)
    logger.info(
        "Chat request completed user_id=%s conv_id=%s msg_id=%s duration_ms=%d",
        user_id,
        conversation.id,
        assistant_msg.id,
        duration_ms,
    )

    return ChatResponse(
        conversation_id=conversation.id,
        message_id=assistant_msg.id,
        role="assistant",
        content=assistant_reply,
        created_at=assistant_msg.created_at,
    )
