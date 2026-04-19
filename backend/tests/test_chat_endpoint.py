"""
Tests for POST /api/{user_id}/chat endpoint.

Covers US8 (security: 401, 403, 200) and US7 (error responses).
The agent runner is mocked so tests don't require an OpenAI API key.
"""
import pytest
from unittest.mock import AsyncMock, patch


# ---------------------------------------------------------------------------
# US8: Authentication and authorization
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_chat_missing_token(client, test_user):
    """T015: No Authorization header → 401."""
    resp = await client.post(
        f"/api/{test_user.id}/chat",
        json={"message": "Hello"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_chat_invalid_token(client, test_user):
    """T015: Invalid token → 401."""
    resp = await client.post(
        f"/api/{test_user.id}/chat",
        json={"message": "Hello"},
        headers={"Authorization": "Bearer invalid-token-xyz"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_chat_mismatched_user_id(client, test_user, test_user_b, auth_headers):
    """T016: Valid token for user_a but path user_id is user_b → 403."""
    resp = await client.post(
        f"/api/{test_user_b.id}/chat",  # user_b's path
        json={"message": "Hello"},
        headers=auth_headers,  # user_a's token
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_chat_empty_message(client, test_user, auth_headers):
    """T015: Empty message → 422 validation error before agent runs."""
    resp = await client.post(
        f"/api/{test_user.id}/chat",
        json={"message": ""},
        headers=auth_headers,
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_chat_message_too_long(client, test_user, auth_headers):
    """T015: Message exceeding 4000 chars → 422."""
    resp = await client.post(
        f"/api/{test_user.id}/chat",
        json={"message": "x" * 4001},
        headers=auth_headers,
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_chat_missing_message_field(client, test_user, auth_headers):
    """T015: Missing message field → 422."""
    resp = await client.post(
        f"/api/{test_user.id}/chat",
        json={},
        headers=auth_headers,
    )
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# US8: Successful authenticated chat
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_chat_success(client, test_user, auth_headers):
    """T021/T022: Valid token + matching user_id → 200 ChatResponse."""
    with patch(
        "app.agents.runner.run_agent",
        new=AsyncMock(return_value="I've added your task!"),
    ):
        resp = await client.post(
            f"/api/{test_user.id}/chat",
            json={"message": "Add a task to buy groceries"},
            headers=auth_headers,
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["role"] == "assistant"
    assert data["content"] == "I've added your task!"
    assert "conversation_id" in data
    assert "message_id" in data
    assert "created_at" in data


@pytest.mark.asyncio
async def test_chat_creates_conversation_on_first_request(client, test_user, auth_headers, db_session):
    """T021: First chat request auto-creates a conversation."""
    from sqlalchemy import select
    from app.models.conversation import Conversation

    with patch(
        "app.agents.runner.run_agent",
        new=AsyncMock(return_value="Hello!"),
    ):
        resp = await client.post(
            f"/api/{test_user.id}/chat",
            json={"message": "Hi"},
            headers=auth_headers,
        )
    assert resp.status_code == 200

    result = await db_session.execute(
        select(Conversation).where(Conversation.user_id == test_user.id)
    )
    conv = result.scalars().first()
    assert conv is not None


@pytest.mark.asyncio
async def test_chat_persists_both_messages(client, test_user, auth_headers, db_session):
    """T022: Atomic persistence — both user and assistant messages stored."""
    from sqlalchemy import select
    from app.models.conversation import Conversation
    from app.models.message import Message

    with patch(
        "app.agents.runner.run_agent",
        new=AsyncMock(return_value="Task added!"),
    ):
        resp = await client.post(
            f"/api/{test_user.id}/chat",
            json={"message": "Add buy groceries"},
            headers=auth_headers,
        )
    assert resp.status_code == 200
    conv_id = resp.json()["conversation_id"]

    result = await db_session.execute(
        select(Message)
        .where(Message.conversation_id == conv_id)
        .order_by(Message.created_at)
    )
    messages = list(result.scalars().all())
    assert len(messages) == 2
    assert messages[0].role == "user"
    assert messages[0].content == "Add buy groceries"
    assert messages[1].role == "assistant"
    assert messages[1].content == "Task added!"


# ---------------------------------------------------------------------------
# US7: Error responses — human-readable
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_chat_agent_timeout_returns_504(client, test_user, auth_headers):
    """T041: Agent timeout → HTTP 504 with readable message."""
    import asyncio

    with patch(
        "app.agents.runner.run_agent",
        new=AsyncMock(side_effect=asyncio.TimeoutError()),
    ):
        resp = await client.post(
            f"/api/{test_user.id}/chat",
            json={"message": "Hello"},
            headers=auth_headers,
        )
    assert resp.status_code == 504
    assert "detail" in resp.json()
    detail = resp.json()["detail"]
    assert "too long" in detail.lower() or "timeout" in detail.lower()


@pytest.mark.asyncio
async def test_chat_agent_error_returns_200_with_fallback(client, test_user, auth_headers):
    """T041: Agent raises generic exception → 200 with graceful fallback reply (still persisted)."""
    with patch(
        "app.agents.runner.run_agent",
        new=AsyncMock(side_effect=RuntimeError("Model overload")),
    ):
        resp = await client.post(
            f"/api/{test_user.id}/chat",
            json={"message": "Hello"},
            headers=auth_headers,
        )
    # Graceful degradation: still returns 200 with a human-readable fallback
    assert resp.status_code == 200
    data = resp.json()
    assert data["role"] == "assistant"
    assert len(data["content"]) > 0  # Not empty
