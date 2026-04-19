"""add_task MCP tool — creates a new task for the authenticated user.

user_id and session_token are read from environment variables (injected by the
agent runner). They are NEVER tool parameters — the AI model cannot override them.
"""
import os
from typing import Optional

import httpx


def add_task(title: str, description: Optional[str] = None) -> dict:
    """Create a new task.

    Args:
        title: Task title (1-500 chars)
        description: Optional task description
    """
    user_id = os.environ.get("USER_ID", "")
    session_token = os.environ.get("SESSION_TOKEN", "")
    base_url = os.environ.get("INTERNAL_API_URL", "http://localhost:8000")

    if not user_id or not session_token:
        return {"error": "internal_error", "message": "Missing user context"}

    payload: dict = {"title": title}
    if description:
        payload["description"] = description

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                f"{base_url}/api/{user_id}/tasks",
                json=payload,
                headers={"Authorization": f"Bearer {session_token}"},
            )
        if resp.status_code == 201:
            return resp.json()
        return {
            "error": "creation_failed",
            "message": f"Task API returned {resp.status_code}",
        }
    except httpx.RequestError as e:
        return {"error": "internal_error", "message": str(e)}
