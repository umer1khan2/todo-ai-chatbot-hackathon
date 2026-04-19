"""
runner.py — Agent runner for the Todo AI Chatbot.

Spawns the MCP server as a subprocess via stdio, injects user_id and
session_token as environment variables (NEVER as tool parameters), and
runs the OpenAI Agent with the conversation history.
"""
import asyncio
import logging
import os
import sys
from typing import Any

from app.agents.todo_agent import SYSTEM_PROMPT
from app.config import settings

logger = logging.getLogger(__name__)

# Path to the mcp_server.py entry point (relative to backend/)
_MCP_SERVER_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "mcp_server.py",
)


async def run_agent(
    user_id: str,
    session_token: str,
    history: list[dict[str, str]],
    new_message: str,
) -> str:
    """
    Run the AI agent with the conversation history and user message.

    Args:
        user_id: Authenticated user's ID (from session, never from message content)
        session_token: Bearer token for internal API calls
        history: Previous messages [{role, content}, ...] — last 20 used for AI context
        new_message: The user's new message text

    Returns:
        The assistant's plain-language reply.

    Raises:
        asyncio.TimeoutError: When AI inference exceeds AGENT_TIMEOUT_SECONDS
        Exception: On agent or MCP server failure
    """
    try:
        from agents import Agent, Runner  # type: ignore[import]
        from agents.mcp import MCPServerStdio  # type: ignore[import]
    except ImportError:
        logger.error("openai-agents package not installed. Run: pip install openai-agents")
        raise RuntimeError("AI agent package not available")

    # Set OpenAI API key in environment
    if settings.OPENAI_API_KEY:
        os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY

    # Environment for the MCP subprocess — user_id injected server-side
    mcp_env = {
        **os.environ,
        "USER_ID": user_id,
        "SESSION_TOKEN": session_token,
        "INTERNAL_API_URL": settings.INTERNAL_API_URL,
    }

    # Build input messages: last 20 history messages + new user message
    input_messages: list[dict[str, Any]] = [
        {"role": msg["role"], "content": msg["content"]}
        for msg in history[-20:]
    ]
    input_messages.append({"role": "user", "content": new_message})

    logger.info(
        "Running agent for user_id=%s, history_len=%d",
        user_id,
        len(history),
    )

    async with MCPServerStdio(
        params={
            "command": sys.executable,
            "args": [_MCP_SERVER_PATH],
            "env": mcp_env,
        },
        cache_tools_list=True,
    ) as mcp_server:
        agent = Agent(
            name="todo-assistant",
            model=settings.AGENT_MODEL,
            instructions=SYSTEM_PROMPT,
            mcp_servers=[mcp_server],
        )

        result = await asyncio.wait_for(
            Runner.run(agent, input=input_messages),
            timeout=settings.AGENT_TIMEOUT_SECONDS,
        )

    reply: str = result.final_output or "I processed your request, but I'm not sure how to summarize the result. Please try again."
    logger.info("Agent completed for user_id=%s", user_id)
    return reply
