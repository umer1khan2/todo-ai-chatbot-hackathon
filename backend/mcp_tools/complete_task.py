"""complete_task MCP tool — marks a task as complete (toggles via PATCH /complete)."""
import os

import httpx


def complete_task(task_id: str) -> dict:
    """Mark a task as complete.

    Args:
        task_id: The ID of the task to mark complete
    """
    user_id = os.environ.get("USER_ID", "")
    session_token = os.environ.get("SESSION_TOKEN", "")
    base_url = os.environ.get("INTERNAL_API_URL", "http://localhost:8000")

    if not user_id or not session_token:
        return {"error": "internal_error", "message": "Missing user context"}

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.patch(
                f"{base_url}/api/{user_id}/tasks/{task_id}/complete",
                headers={"Authorization": f"Bearer {session_token}"},
            )
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code == 404:
            return {"error": "not_found", "message": "Task not found"}
        return {
            "error": "update_failed",
            "message": f"Task API returned {resp.status_code}",
        }
    except httpx.RequestError as e:
        return {"error": "internal_error", "message": str(e)}
