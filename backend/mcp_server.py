"""
mcp_server.py — MCP server entry point (stdio transport).

Run by the agent runner as a subprocess. Receives authentication context via:
  USER_ID         — the verified user's ID (from their session)
  SESSION_TOKEN   — the Bearer token for internal task API calls
  INTERNAL_API_URL — base URL of the task API

Tool parameters NEVER include user_id — it is always taken from the environment.
This prevents the AI model from overriding user identity through crafted inputs.
"""
import sys
import os

# Ensure the backend directory is on the Python path for mcp_tools imports
_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from mcp.server.fastmcp import FastMCP

from mcp_tools.add_task import add_task
from mcp_tools.list_tasks import list_tasks
from mcp_tools.complete_task import complete_task
from mcp_tools.update_task import update_task
from mcp_tools.delete_task import delete_task

mcp = FastMCP("todo-assistant")

# Register all five task management tools
mcp.tool()(add_task)
mcp.tool()(list_tasks)
mcp.tool()(complete_task)
mcp.tool()(update_task)
mcp.tool()(delete_task)

if __name__ == "__main__":
    mcp.run()
