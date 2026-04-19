"""update_task MCP tool — updates a task's title and/or description."""
import os
from typing import Optional

import httpx


def update_task(
    task_id: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
) -> dict:
    """Update a task's title and/or description.

    Args:
        task_id: The ID of the task to update
        title: New title (optional, but at least one of title/description required)
        description: New description (optional)
    """
    user_id = os.environ.get("USER_ID", "")
    session_token = os.environ.get("SESSION_TOKEN", "")
    base_url = os.environ.get("INTERNAL_API_URL", "http://localhost:8000")

    if not user_id or not session_token:
        return {"error": "internal_error", "message": "Missing user context"}

    if title is None and description is None:
        return {
            "error": "invalid_input",
            "message": "At least one of title or description must be provided",
        }

    try:
        with httpx.Client(timeout=10.0) as client:
            # GET current task to fill required PUT fields
            get_resp = client.get(
                f"{base_url}/api/{user_id}/tasks/{task_id}",
                headers={"Authorization": f"Bearer {session_token}"},
            )
            if get_resp.status_code == 404:
                return {"error": "not_found", "message": "Task not found"}
            if get_resp.status_code != 200:
                return {
                    "error": "fetch_failed",
                    "message": f"Task API returned {get_resp.status_code}",
                }

            current = get_resp.json()
            payload: dict = {
                "title": title if title is not None else current.get("title", ""),
                "description": description if description is not None else current.get("description"),
                "priority": current.get("priority", "medium"),
            }
            if current.get("due_date"):
                payload["due_date"] = current["due_date"]

            put_resp = client.put(
                f"{base_url}/api/{user_id}/tasks/{task_id}",
                json=payload,
                headers={"Authorization": f"Bearer {session_token}"},
            )

        if put_resp.status_code == 200:
            return put_resp.json()
        if put_resp.status_code == 404:
            return {"error": "not_found", "message": "Task not found"}
        return {
            "error": "update_failed",
            "message": f"Task API returned {put_resp.status_code}",
        }
    except httpx.RequestError as e:
        return {"error": "internal_error", "message": str(e)}
