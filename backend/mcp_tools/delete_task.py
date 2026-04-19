"""delete_task MCP tool — permanently deletes a task."""
import os

import httpx


def delete_task(task_id: str) -> dict:
    """Permanently delete a task.

    Args:
        task_id: The ID of the task to delete
    """
    user_id = os.environ.get("USER_ID", "")
    session_token = os.environ.get("SESSION_TOKEN", "")
    base_url = os.environ.get("INTERNAL_API_URL", "http://localhost:8000")

    if not user_id or not session_token:
        return {"error": "internal_error", "message": "Missing user context"}

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.delete(
                f"{base_url}/api/{user_id}/tasks/{task_id}",
                headers={"Authorization": f"Bearer {session_token}"},
            )
        if resp.status_code in (200, 204):
            return {"deleted": True, "task_id": task_id}
        if resp.status_code == 404:
            return {"error": "not_found", "message": "Task not found"}
        return {
            "error": "delete_failed",
            "message": f"Task API returned {resp.status_code}",
        }
    except httpx.RequestError as e:
        return {"error": "internal_error", "message": str(e)}
