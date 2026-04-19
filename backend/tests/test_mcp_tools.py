"""
Tests for MCP tool functions (unit tests with httpx mocking).

Tests each tool's logic directly without spawning the MCP subprocess.
"""
import os
import pytest
from unittest.mock import patch, MagicMock


# ---------------------------------------------------------------------------
# Helpers: set env vars for tools
# ---------------------------------------------------------------------------

def _set_env(user_id="user-123", token="test-token", base_url="http://localhost:8000"):
    return {
        "USER_ID": user_id,
        "SESSION_TOKEN": token,
        "INTERNAL_API_URL": base_url,
    }


# ---------------------------------------------------------------------------
# add_task
# ---------------------------------------------------------------------------


def test_add_task_success():
    """T024: add_task returns created task on 201."""
    mock_resp = MagicMock()
    mock_resp.status_code = 201
    mock_resp.json.return_value = {"id": "task-1", "title": "buy milk", "completed": False}

    with patch.dict(os.environ, _set_env()):
        with patch("httpx.Client") as MockClient:
            MockClient.return_value.__enter__.return_value.post.return_value = mock_resp
            from mcp_tools.add_task import add_task
            result = add_task(title="buy milk")

    assert result["id"] == "task-1"
    assert result["title"] == "buy milk"


def test_add_task_missing_context():
    """add_task returns error when env vars missing."""
    with patch.dict(os.environ, {"USER_ID": "", "SESSION_TOKEN": "", "INTERNAL_API_URL": "http://localhost:8000"}):
        from mcp_tools.add_task import add_task
        result = add_task(title="buy milk")
    assert result.get("error") == "internal_error"


def test_add_task_api_error():
    """add_task returns creation_failed on non-201."""
    mock_resp = MagicMock()
    mock_resp.status_code = 500

    with patch.dict(os.environ, _set_env()):
        with patch("httpx.Client") as MockClient:
            MockClient.return_value.__enter__.return_value.post.return_value = mock_resp
            from mcp_tools.add_task import add_task
            result = add_task(title="buy milk")

    assert result.get("error") == "creation_failed"


# ---------------------------------------------------------------------------
# list_tasks
# ---------------------------------------------------------------------------


def test_list_tasks_success():
    """T029: list_tasks returns array of tasks."""
    tasks = [{"id": "t1", "title": "buy milk"}, {"id": "t2", "title": "call Bob"}]
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = tasks

    with patch.dict(os.environ, _set_env()):
        with patch("httpx.Client") as MockClient:
            MockClient.return_value.__enter__.return_value.get.return_value = mock_resp
            from mcp_tools.list_tasks import list_tasks
            result = list_tasks()

    assert len(result) == 2
    assert result[0]["title"] == "buy milk"


def test_list_tasks_empty():
    """T030: list_tasks returns empty list when no tasks."""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = []

    with patch.dict(os.environ, _set_env()):
        with patch("httpx.Client") as MockClient:
            MockClient.return_value.__enter__.return_value.get.return_value = mock_resp
            from mcp_tools.list_tasks import list_tasks
            result = list_tasks()

    assert result == []


def test_list_tasks_paginated_response():
    """list_tasks handles paginated response with 'items' key."""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"items": [{"id": "t1", "title": "task"}], "total": 1}

    with patch.dict(os.environ, _set_env()):
        with patch("httpx.Client") as MockClient:
            MockClient.return_value.__enter__.return_value.get.return_value = mock_resp
            from mcp_tools.list_tasks import list_tasks
            result = list_tasks()

    assert len(result) == 1


# ---------------------------------------------------------------------------
# complete_task
# ---------------------------------------------------------------------------


def test_complete_task_success():
    """T034: complete_task returns updated task on 200."""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"id": "t1", "completed": True}

    with patch.dict(os.environ, _set_env()):
        with patch("httpx.Client") as MockClient:
            MockClient.return_value.__enter__.return_value.patch.return_value = mock_resp
            from mcp_tools.complete_task import complete_task
            result = complete_task(task_id="t1")

    assert result["completed"] is True


def test_complete_task_not_found():
    """T035: complete_task returns not_found on 404."""
    mock_resp = MagicMock()
    mock_resp.status_code = 404

    with patch.dict(os.environ, _set_env()):
        with patch("httpx.Client") as MockClient:
            MockClient.return_value.__enter__.return_value.patch.return_value = mock_resp
            from mcp_tools.complete_task import complete_task
            result = complete_task(task_id="nonexistent")

    assert result.get("error") == "not_found"


# ---------------------------------------------------------------------------
# update_task
# ---------------------------------------------------------------------------


def test_update_task_success():
    """T044: update_task returns updated task on 200."""
    get_resp = MagicMock()
    get_resp.status_code = 200
    get_resp.json.return_value = {"id": "t1", "title": "old title", "priority": "medium", "description": None}

    put_resp = MagicMock()
    put_resp.status_code = 200
    put_resp.json.return_value = {"id": "t1", "title": "new title", "completed": False}

    with patch.dict(os.environ, _set_env()):
        with patch("httpx.Client") as MockClient:
            client_instance = MockClient.return_value.__enter__.return_value
            client_instance.get.return_value = get_resp
            client_instance.put.return_value = put_resp
            from mcp_tools.update_task import update_task
            result = update_task(task_id="t1", title="new title")

    assert result["title"] == "new title"


def test_update_task_no_fields():
    """update_task returns invalid_input when neither title nor description provided."""
    with patch.dict(os.environ, _set_env()):
        from mcp_tools.update_task import update_task
        result = update_task(task_id="t1")
    assert result.get("error") == "invalid_input"


def test_update_task_not_found():
    """T045: update_task returns not_found when task doesn't exist."""
    get_resp = MagicMock()
    get_resp.status_code = 404

    with patch.dict(os.environ, _set_env()):
        with patch("httpx.Client") as MockClient:
            MockClient.return_value.__enter__.return_value.get.return_value = get_resp
            from mcp_tools.update_task import update_task
            result = update_task(task_id="t1", title="new")

    assert result.get("error") == "not_found"


# ---------------------------------------------------------------------------
# delete_task
# ---------------------------------------------------------------------------


def test_delete_task_success():
    """T049: delete_task returns deleted confirmation on 204."""
    mock_resp = MagicMock()
    mock_resp.status_code = 204

    with patch.dict(os.environ, _set_env()):
        with patch("httpx.Client") as MockClient:
            MockClient.return_value.__enter__.return_value.delete.return_value = mock_resp
            from mcp_tools.delete_task import delete_task
            result = delete_task(task_id="t1")

    assert result["deleted"] is True
    assert result["task_id"] == "t1"


def test_delete_task_not_found():
    """T050: delete_task returns not_found on 404."""
    mock_resp = MagicMock()
    mock_resp.status_code = 404

    with patch.dict(os.environ, _set_env()):
        with patch("httpx.Client") as MockClient:
            MockClient.return_value.__enter__.return_value.delete.return_value = mock_resp
            from mcp_tools.delete_task import delete_task
            result = delete_task(task_id="nonexistent")

    assert result.get("error") == "not_found"


def test_delete_task_cross_user_isolation():
    """T050: delete_task uses USER_ID from env, not a passed user_id parameter."""
    mock_resp = MagicMock()
    mock_resp.status_code = 404  # Would be 404 for another user's task

    with patch.dict(os.environ, {**_set_env(user_id="user-a"), }):
        with patch("httpx.Client") as MockClient:
            mock_client = MockClient.return_value.__enter__.return_value
            mock_client.delete.return_value = mock_resp
            from mcp_tools.delete_task import delete_task
            delete_task(task_id="task-owned-by-user-b")

            # Verify the URL used user-a's ID from env, not from any parameter
            call_args = mock_client.delete.call_args
            url = call_args[0][0]
            assert "/user-a/" in url
