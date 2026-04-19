"""Message model — a single turn in a conversation. Immutable after creation."""
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import CheckConstraint, Index, Text
from sqlmodel import Column, Field, SQLModel

UTC = timezone.utc


class Message(SQLModel, table=True):
    """A single turn in a conversation. Never updated after creation."""

    __tablename__ = "message"
    __table_args__ = (
        Index("idx_message_conversation_created", "conversation_id", "created_at"),
        CheckConstraint("role IN ('user', 'assistant')", name="chk_message_role"),
    )

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    conversation_id: str = Field(foreign_key="conversation.id", nullable=False, index=True)
    role: str = Field(max_length=16, nullable=False)  # "user" or "assistant"
    content: str = Field(sa_column=Column(Text, nullable=False))
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), nullable=False
    )
