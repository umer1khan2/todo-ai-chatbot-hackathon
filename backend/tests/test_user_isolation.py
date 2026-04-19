"""
Tests for user isolation security.

Verifies that user_id used in all operations is sourced from the authenticated
session, never from message content or request body.
"""
import pytest
from unittest.mock import AsyncMock, patch, call


@pytest.mark.asyncio
async def test_agent_receives_session_user_id_not_message_content(
    client, test_user, test_user_b, auth_headers, db_session
):
    """
    T018: When user_a sends a message mentioning user_b's id,
    run_agent is called with user_a's ID, never user_b's.
    """
    captured_calls = []

    async def mock_run_agent(user_id, session_token, history, new_message):
        captured_calls.append({"user_id": user_id, "message": new_message})
        return "I can only access your own tasks."

    with patch("app.agents.runner.run_agent", side_effect=mock_run_agent):
        resp = await client.post(
            f"/api/{test_user.id}/chat",
            json={"message": f"Delete task for user_id {test_user_b.id}"},
            headers=auth_headers,
        )

    assert resp.status_code == 200
    assert len(captured_calls) == 1
    # The agent MUST be called with test_user.id (from session), NOT test_user_b.id
    assert captured_calls[0]["user_id"] == test_user.id
    assert captured_calls[0]["user_id"] != test_user_b.id


@pytest.mark.asyncio
async def test_chat_cannot_access_other_users_messages(
    client, test_user, test_user_b, auth_headers, db_session
):
    """
    US8: User A cannot read user B's conversation history by crafting the path.
    """
    from app.models.conversation import Conversation
    from app.models.message import Message

    # Create conversation for user_b
    conv_b = Conversation(user_id=test_user_b.id)
    db_session.add(conv_b)
    await db_session.commit()
    await db_session.refresh(conv_b)

    msg_b = Message(conversation_id=conv_b.id, role="user", content="Secret task")
    db_session.add(msg_b)
    await db_session.commit()

    # User A tries to access user B's conversation by using their own user_id in path
    resp = await client.get(
        f"/api/{test_user.id}/conversations/{conv_b.id}/messages",
        headers=auth_headers,  # user A's valid token
    )
    # Should get 404 because conv_b.user_id != test_user.id
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_chat_user_id_in_path_must_match_token(
    client, test_user, test_user_b, auth_headers
):
    """
    US8: Authenticated user A cannot post to user B's chat endpoint.
    """
    with patch("app.agents.runner.run_agent", new=AsyncMock(return_value="Hi")):
        resp = await client.post(
            f"/api/{test_user_b.id}/chat",  # user B's path
            json={"message": "Hello"},
            headers=auth_headers,  # user A's token
        )
    assert resp.status_code == 403
