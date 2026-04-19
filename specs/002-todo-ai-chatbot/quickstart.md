# Quickstart: Todo AI Chatbot (Phase III)

**Branch**: `002-todo-ai-chatbot` | **Date**: 2026-03-14

---

## Prerequisites

- Phase II backend and frontend running (tasks API and auth operational)
- Python 3.11+ with `pip`
- Node.js 20+ with `npm`
- Neon PostgreSQL connection string
- OpenAI API key (or compatible provider key)

---

## Environment Setup

### Backend `.env`

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:password@host/dbname

# Auth
JWT_SECRET=<same secret used in Phase II>

# AI Agent
OPENAI_API_KEY=sk-...
AGENT_MODEL=gpt-4o-mini          # or claude-sonnet-4-6, etc.
AGENT_TIMEOUT_SECONDS=25

# Internal service token (MCP tools → task API)
INTERNAL_API_URL=http://localhost:8000
INTERNAL_SERVICE_TOKEN=<long-lived internal JWT or static secret>

# Rate limiting
RATE_LIMIT_PER_MINUTE=60
```

### Frontend `.env.local`

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
BETTER_AUTH_SECRET=<auth secret>
BETTER_AUTH_URL=http://localhost:3000
```

---

## Installation

### Backend

```bash
cd backend
pip install -r requirements.txt
# New dependencies added: openai-agents, mcp, httpx
```

### Frontend

```bash
cd frontend
npm install
# New dependencies added: @openai/chatkit
```

---

## Database Migration

```bash
cd backend
# Create conversations and messages tables
python -m alembic upgrade head
# OR if using SQLModel create_all:
python -c "from database import create_tables; import asyncio; asyncio.run(create_tables())"
```

Tables created:
- `conversations` — one per user
- `messages` — per-turn chat history

---

## Running Locally

### Start Backend

```bash
cd backend
uvicorn main:app --reload --port 8000
```

The MCP server (`mcp_server.py`) is spawned automatically as a subprocess by the agent runner — no separate startup needed.

### Start Frontend

```bash
cd frontend
npm run dev
# Opens at http://localhost:3000
```

---

## Testing the Chat Endpoint

### Manual test (requires valid JWT from Phase II auth):

```bash
# 1. Get a JWT (replace with your auth endpoint)
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"pass"}' | jq -r '.token')

USER_ID="<your-user-uuid>"

# 2. Send a chat message
curl -X POST http://localhost:8000/api/$USER_ID/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Add a task to buy groceries"}'

# Expected response:
# {
#   "conversation_id": "...",
#   "message_id": "...",
#   "role": "assistant",
#   "content": "Done! I've added 'buy groceries' to your task list.",
#   "created_at": "..."
# }

# 3. Verify task was created
curl http://localhost:8000/api/$USER_ID/tasks \
  -H "Authorization: Bearer $TOKEN"

# 4. Load conversation history
CONV_ID="<conversation_id from step 2>"
curl http://localhost:8000/api/$USER_ID/conversations/$CONV_ID/messages \
  -H "Authorization: Bearer $TOKEN"
```

### Run tests

```bash
cd backend
pytest tests/test_chat_endpoint.py tests/test_mcp_tools.py tests/test_user_isolation.py -v
```

---

## Key Files

| File | Purpose |
|------|---------|
| `backend/routes/chat.py` | Chat endpoint: JWT auth, agent invocation, atomic persistence |
| `backend/agents/runner.py` | Agent runner: history injection, MCP server connection |
| `backend/agents/todo_agent.py` | Agent definition: system prompt, model config |
| `backend/mcp_server.py` | MCP server entry: registers all 5 tools |
| `backend/mcp_tools/` | Tool implementations (5 files) |
| `backend/models/conversation.py` | Conversation SQLModel |
| `backend/models/message.py` | Message SQLModel |
| `frontend/app/chat/page.tsx` | Chat page (authenticated, server component) |
| `frontend/components/chat/ChatInterface.tsx` | ChatKit wrapper component |

---

## Architecture Decision Summary

- **One conversation per user** in Phase III (auto-created on first chat)
- **20-message AI context window** — full history stored in DB, last 20 sent to AI
- **MCP server via stdio** — spawned as subprocess per agent run (no persistent MCP service)
- **Atomic message persistence** — both user + assistant messages in one transaction
- **JWT-first security** — verification before any DB or AI access
- **No streaming** in Phase III — full response returned after agent completes
