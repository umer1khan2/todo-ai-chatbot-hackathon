"""
Tests for GET /api/{user_id}/conversations/{conversation_id}/messages endpoint.

Covers US6 (persistent conversation history) and security (T054, T055).
"""
import pytest
from unittest.mock import AsyncMock, patch

from app.models.conversation import Conversation
from app.models.message import Message


async def _seed_conversation(db_session, user_id: str) -> tuple[Conversation, list[Message]]:
    """Helper: create a conversation with 3 messages for a user."""
    from datetime import datetime, timezone
    UTC = timezone.utc

    conv = Conversation(user_id=user_id)
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    msgs = []
    for i, (role, content) in enumerate([
        ("user", "Add buy milk"),
        ("assistant", "Done! Added 'buy milk'."),
        ("user", "What are my tasks?"),
    ]):
        msg = Message(conversation_id=conv.id, role=role, content=content)
        db_session.add(msg)
        msgs.append(msg)
    await db_session.commit()
    for m in msgs:
        await db_session.refresh(m)

    return conv, msgs


# ---------------------------------------------------------------------------
# US6: Message history retrieval
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_messages_returns_ordered_history(client, test_user, auth_headers, db_session):
    """T054: GET messages returns all messages in created_at order."""
    conv, _ = await _seed_conversation(db_session, test_user.id)

    resp = await client.get(
        f"/api/{test_user.id}/conversations/{conv.id}/messages",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["conversation_id"] == conv.id
    msgs = data["messages"]
    assert len(msgs) == 3
    assert msgs[0]["role"] == "user"
    assert msgs[0]["content"] == "Add buy milk"
    assert msgs[1]["role"] == "assistant"
    assert msgs[2]["role"] == "user"


@pytest.mark.asyncio
async def test_get_messages_empty_conversation(client, test_user, auth_headers, db_session):
    """T054: Empty conversation returns empty message list."""
    conv = Conversation(user_id=test_user.id)
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    resp = await client.get(
        f"/api/{test_user.id}/conversations/{conv.id}/messages",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["messages"] == []


# ---------------------------------------------------------------------------
# Security: cross-user isolation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_messages_cross_user_returns_403(
    client, test_user, test_user_b, auth_headers, db_session
):
    """T055: User A cannot read User B's conversation."""
    conv, _ = await _seed_conversation(db_session, test_user_b.id)

    # User A trying to access user B's conversation via their own user_id path
    resp = await client.get(
        f"/api/{test_user.id}/conversations/{conv.id}/messages",
        headers=auth_headers,
    )
    # conv belongs to user_b, so it won't be found under user_a's path
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_get_messages_mismatched_path_user_id(
    client, test_user, test_user_b, auth_headers_b, db_session
):
    """T055: Valid token for user_b but path user_id is user_a → 403."""
    conv, _ = await _seed_conversation(db_session, test_user_b.id)

    resp = await client.get(
        f"/api/{test_user.id}/conversations/{conv.id}/messages",
        headers=auth_headers_b,  # user_b's token
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_get_messages_missing_token(client, test_user, db_session):
    """T054: No token → 401."""
    conv = Conversation(user_id=test_user.id)
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    resp = await client.get(
        f"/api/{test_user.id}/conversations/{conv.id}/messages",
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_messages_nonexistent_conversation(client, test_user, auth_headers):
    """T054: Non-existent conversation → 404."""
    resp = await client.get(
        f"/api/{test_user.id}/conversations/nonexistent-id/messages",
        headers=auth_headers,
    )
    assert resp.status_code == 404
