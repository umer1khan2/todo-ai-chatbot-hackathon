"""Conversation model — groups all messages for a single user."""
from datetime import datetime, timezone
from uuid import uuid4

from sqlmodel import Field, SQLModel

UTC = timezone.utc


class Conversation(SQLModel, table=True):
    """One conversation per user (Phase III). Groups all messages for a single user."""

    __tablename__ = "conversation"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    user_id: str = Field(foreign_key="user.id", nullable=False, index=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), nullable=False
    )
