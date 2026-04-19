"""list_tasks MCP tool — lists tasks for the authenticated user."""
import os
from typing import Optional

import httpx


def list_tasks(include_completed: bool = False) -> list:
    """List tasks for the user.

    Args:
        include_completed: Whether to include completed tasks (default: False)
    """
    user_id = os.environ.get("USER_ID", "")
    session_token = os.environ.get("SESSION_TOKEN", "")
    base_url = os.environ.get("INTERNAL_API_URL", "http://localhost:8000")

    if not user_id or not session_token:
        return [{"error": "internal_error", "message": "Missing user context"}]

    params = {}
    if include_completed:
        params["completed"] = "true"

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(
                f"{base_url}/api/{user_id}/tasks",
                params=params,
                headers={"Authorization": f"Bearer {session_token}"},
            )
        if resp.status_code == 200:
            data = resp.json()
            # Handle both plain list and paginated {"items": [...]} responses
            if isinstance(data, list):
                return data
            if isinstance(data, dict) and "items" in data:
                return data["items"]
            return []
        return [{"error": "fetch_failed", "message": f"Task API returned {resp.status_code}"}]
    except httpx.RequestError as e:
        return [{"error": "internal_error", "message": str(e)}]
