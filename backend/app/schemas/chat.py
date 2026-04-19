"""Pydantic schemas for Phase III chat endpoints."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Request body for POST /api/{user_id}/chat."""

    message: str = Field(
        min_length=1,
        max_length=4000,
        description="Natural language message from the user",
    )


class ChatResponse(BaseModel):
    """Response body for POST /api/{user_id}/chat."""

    conversation_id: str
    message_id: str
    role: Literal["assistant"] = "assistant"
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageItemResponse(BaseModel):
    """A single message in conversation history."""

    message_id: str
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageHistoryResponse(BaseModel):
    """Response body for GET /api/{user_id}/conversations/{conversation_id}/messages."""

    conversation_id: str
    messages: list[MessageItemResponse]
