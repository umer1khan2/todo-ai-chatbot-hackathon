---
id: "003"
title: Todo AI Chatbot Phase III Implementation
stage: implement
date: 2026-03-14
surface: agent
model: claude-sonnet-4-6
feature: 002-todo-ai-chatbot
branch: 002-todo-ai-chatbot
user: User
command: /sp.implement
labels: ["implementation","fastapi","openai-agents","mcp","nextjs","testing"]
links:
  spec: specs/002-todo-ai-chatbot/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - backend/requirements.txt
  - backend/app/config.py
  - backend/app/models/conversation.py
  - backend/app/models/message.py
  - backend/migrations/versions/002_add_chat_tables.py
  - backend/mcp_tools/__init__.py
  - backend/mcp_tools/add_task.py
  - backend/mcp_tools/list_tasks.py
  - backend/mcp_tools/complete_task.py
  - backend/mcp_tools/update_task.py
  - backend/mcp_tools/delete_task.py
  - backend/mcp_server.py
  - backend/app/agents/__init__.py
  - backend/app/agents/todo_agent.py
  - backend/app/agents/runner.py
  - backend/app/schemas/chat.py
  - backend/app/routers/chat.py
  - backend/app/routers/messages.py
  - backend/app/main.py
  - backend/tests/conftest.py
  - backend/tests/test_chat_endpoint.py
  - backend/tests/test_messages_endpoint.py
  - backend/tests/test_user_isolation.py
  - backend/tests/test_mcp_tools.py
  - backend/.env.example
  - frontend/lib/api.ts
  - frontend/components/chat/MessageList.tsx
  - frontend/components/chat/ChatInterface.tsx
  - frontend/app/chat/page.tsx
tests:
  - backend/tests/test_chat_endpoint.py (11 tests — auth 401/403, validation 422, success 200, timeout 504, graceful fallback)
  - backend/tests/test_messages_endpoint.py (6 tests — history retrieval, cross-user isolation 403/404)
  - backend/tests/test_user_isolation.py (3 tests — session user_id over message content, path mismatch 403)
  - backend/tests/test_mcp_tools.py (14 tests — all 5 MCP tools with httpx mocking)
---

## Prompt

Feature branch: 002-todo-ai-chatbot
Tasks file: specs/002-todo-ai-chatbot/tasks.md

Execute the implementation plan by processing and executing all tasks defined in tasks.md.

Implementation instructions:
1. Atomic persistence: use session.add() for both user and assistant messages, then a single await session.commit() — never two separate commits.
2. Frontend uses Better Auth client: authClient.useSession() for user info, authClient.getSession() for the raw session token.
3. MCP tools read USER_ID and SESSION_TOKEN from environment variables (injected by the agent runner), never from tool parameters.
4. The agent runner spawns MCP server as stdio subprocess via MCPServerStdio, injecting env vars.
5. Import the runner module at module level in chat.py (from app.agents import runner as _agent_runner) so tests can patch app.agents.runner.run_agent.
6. All IDs are str (UUID4). Table names are singular (conversation, message). AsyncSessionAdapter pattern: add() is sync (no await), commit/refresh/delete are async.
7. Include all 34 tests (11 chat endpoint, 6 messages endpoint, 3 user isolation, 14 MCP tools) with mocked agent runner and httpx calls.
8. Log errors with logger.error(..., exc_info=True). Log info for conversation creation and request completion with duration_ms.
9. Run tests after implementation to verify 34/34 pass.
10. Create frontend ChatInterface with optimistic user message display, auto-scroll, disabled input during pending state, and error display.
11. Add openai-agents>=0.0.7, mcp>=1.0.0, openai>=1.0.0 to backend/requirements.txt.
12. Update backend/.env.example with OPENAI_API_KEY, AGENT_MODEL, AGENT_TIMEOUT_SECONDS, INTERNAL_API_URL.
13. Parallelize independent implementation tasks where possible.

## Response snapshot

All 34 tests pass (34 passed in 9.84s) after full Phase III implementation:

**Backend:**
- `app/models/conversation.py` + `app/models/message.py`: SQLModel tables with UUID str IDs, FK constraints, indexes, CheckConstraint on role
- `migrations/versions/002_add_chat_tables.py`: Alembic migration creating conversation + message tables with CASCADE deletes
- `mcp_tools/`: 5 tools (add/list/complete/update/delete task) reading USER_ID + SESSION_TOKEN from env vars, calling internal REST API via httpx
- `mcp_server.py`: FastMCP server registering all 5 tools via mcp.tool() decorator
- `app/agents/todo_agent.py`: SYSTEM_PROMPT constant with task management persona
- `app/agents/runner.py`: run_agent() spawns MCPServerStdio subprocess with injected env vars, uses asyncio.wait_for() with AGENT_TIMEOUT_SECONDS
- `app/schemas/chat.py`: ChatRequest (min/max length), ChatResponse, MessageItemResponse, MessageHistoryResponse
- `app/routers/chat.py`: POST /{user_id}/chat with full security chain, graceful error handling (504 on timeout, 200 fallback on generic error)
- `app/routers/messages.py`: GET /{user_id}/conversations/{conversation_id}/messages with cross-user 404 isolation
- `app/main.py`: Registered both new routers under /api prefix

**Key fix:** patch target changed from `app.routers.chat.run_agent` to `app.agents.runner.run_agent` by importing runner module at module level.

**Frontend:**
- `frontend/lib/api.ts`: sendChatMessage() + fetchMessageHistory() with Bearer token auth
- `frontend/components/chat/MessageList.tsx`: user messages right/blue, assistant left/white
- `frontend/components/chat/ChatInterface.tsx`: optimistic UI, auto-scroll, disabled during pending, error display
- `frontend/app/chat/page.tsx`: auth guard + redirect, renders ChatInterface

## Outcome

- ✅ Impact: Full Phase III implementation complete — AI chatbot with MCP tool integration, conversation persistence, and chat UI
- 🧪 Tests: 34/34 pass — chat endpoint (11), messages endpoint (6), user isolation (3), MCP tools (14)
- 📁 Files: 29 files created/modified across backend (models, migrations, MCP tools, agent, routes, schemas, tests) and frontend (API client, components, page)
- 🔁 Next prompts: Run `alembic upgrade head` against Neon DB; install Phase III requirements; add chat link to Navbar
- 🧠 Reflection: Module-level import of runner (vs inline import) is critical for test patchability. MCP user isolation via env vars (not tool params) is the correct security pattern.

## Evaluation notes (flywheel)

- Failure modes observed: Patch target mismatch when run_agent was imported inside route function body; async with session.begin() incompatible with AsyncSessionAdapter
- Graders run and results (PASS/FAIL): pytest 34/34 PASS
- Prompt variant (if applicable): null
- Next experiment (smallest change to try): Add streaming support to chat endpoint for progressive assistant responses
