# Implementation Plan: Todo AI Chatbot

**Branch**: `002-todo-ai-chatbot` | **Date**: 2026-03-14 | **Spec**: `specs/002-todo-ai-chatbot/spec.md`
**Input**: Feature specification from `/specs/002-todo-ai-chatbot/spec.md`

---

## Summary

The Todo AI Chatbot adds a natural-language conversational interface on top of the existing task management system. Authenticated users send plain-English messages to a FastAPI endpoint; an OpenAI Agents SDK agent interprets intent, invokes task management tools exposed via an MCP server, and returns a human-readable reply. Conversation history is persisted per-user in Neon PostgreSQL and rendered in a Next.js ChatKit UI. All tool calls are bound to the authenticated user's identity via server-side JWT extraction — message content cannot override the session's `user_id`.

---

## Technical Context

**Language/Version**: Python 3.11+ (backend, MCP server), Node.js 20+ / TypeScript (frontend)
**Primary Dependencies**:
- Backend: FastAPI, `openai-agents` (OpenAI Agents SDK), SQLModel, asyncpg, python-jose, httpx
- MCP Server: `mcp` (Python MCP SDK), httpx (internal task API calls)
- Frontend: Next.js 16+, `@openai/chatkit`, better-auth, Tailwind CSS

**Storage**: Neon Serverless PostgreSQL (existing cluster); two new tables: `conversations`, `messages`
**Testing**: pytest + httpx (backend), Jest + Playwright (frontend)
**Target Platform**: Linux server (backend/MCP), Web browser (frontend)
**Project Type**: Web application (frontend + backend + MCP server)
**Performance Goals**: Chat endpoint p95 < 10 s (AI included); history retrieval p95 < 200 ms
**Constraints**:
- JWT verification MUST precede all AI and DB operations
- `user_id` MUST be sourced exclusively from verified JWT, never from request body
- Message persistence MUST be atomic (both user message and assistant reply or neither)
- MCP server is a trusted internal boundary — not exposed publicly
- No streaming in Phase III

**Scale/Scope**: One conversation per user in Phase III; message history capped at last 20 messages for AI context; full history stored and displayed.

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | Check | Status |
|-----------|-------|--------|
| I. Spec-First Development | spec.md exists with FR, Acceptance Scenarios, and Success Criteria before any code | ✅ PASS |
| II. Agentic Development | All implementation produced via `/sp.plan → /sp.tasks → /sp.implement` | ✅ PASS |
| III. Iterative Refinement | No manual code edits planned; spec refinement if output incorrect | ✅ PASS |
| IV. Separation of Concerns | Frontend/backend/MCP/DB layers clearly separated; contracts in `specs/api/` | ✅ PASS |
| V. Single Source of Truth | spec.md is authoritative; plan derives from spec; no divergence | ✅ PASS |
| API Security | JWT verification before all ops; user_id from JWT only; all DB queries filter by user_id | ✅ PASS |
| No Hardcoded Secrets | All credentials from environment variables | ✅ PASS |

**Gate Result**: All gates pass. Phase 0 research may proceed.

---

## Project Structure

### Documentation (this feature)

```text
specs/002-todo-ai-chatbot/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/
│   ├── chat-api.yaml    # OpenAPI spec for new chat endpoints
│   └── mcp-tools.md     # MCP tool interface contracts
└── tasks.md             # Phase 2 output (/sp.tasks command — NOT created by /sp.plan)
```

### Source Code (repository root)

```text
backend/
├── main.py                          # FastAPI app entry point
├── database.py                      # Async SQLAlchemy engine + session factory
├── models/
│   ├── user.py                      # User SQLModel (existing)
│   ├── task.py                      # Task SQLModel (existing)
│   ├── conversation.py              # Conversation SQLModel (new)
│   └── message.py                   # Message SQLModel (new)
├── routes/
│   ├── tasks.py                     # Task CRUD routes (existing)
│   ├── chat.py                      # POST /api/{user_id}/chat (new)
│   └── messages.py                  # GET conversation messages (new)
├── agents/
│   ├── todo_agent.py                # OpenAI Agent definition + system prompt
│   └── runner.py                    # Agent runner: inject history, run, return reply
├── mcp_server.py                    # MCP server entry point (stdio transport)
├── mcp_tools/
│   ├── __init__.py
│   ├── add_task.py                  # add_task MCP tool
│   ├── list_tasks.py                # list_tasks MCP tool
│   ├── complete_task.py             # complete_task MCP tool
│   ├── update_task.py               # update_task MCP tool
│   └── delete_task.py               # delete_task MCP tool
├── middleware/
│   └── auth.py                      # JWT verification dependency (existing or new)
└── tests/
    ├── test_chat_endpoint.py
    ├── test_mcp_tools.py
    └── test_user_isolation.py

frontend/
├── app/
│   ├── layout.tsx                   # Root layout with Better Auth provider
│   ├── page.tsx                     # Home/redirect page
│   └── chat/
│       └── page.tsx                 # Chat page (authenticated)
├── components/
│   └── chat/
│       ├── ChatInterface.tsx        # ChatKit wrapper, calls backend API
│       └── MessageList.tsx          # Renders ordered message history
├── lib/
│   ├── api.ts                       # Typed API client (fetch wrappers)
│   └── auth.ts                      # Better Auth client config
└── tests/
    └── chat.spec.ts                 # Playwright E2E tests
```

**Structure Decision**: Web application layout (Option 2) — `frontend/` for Next.js, `backend/` for FastAPI + MCP server co-located. MCP server shares the backend Python environment as an internal trusted module launched via stdio subprocess by the agent runner. No public MCP exposure.

---

## System Architecture

### Component Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Browser (User)                               │
│                                                                      │
│  ┌──────────────────────────────────────────┐                       │
│  │  Next.js App (App Router)                 │                       │
│  │  ┌────────────────────────────────────┐   │                       │
│  │  │  ChatInterface (ChatKit component) │   │                       │
│  │  │  - Renders message history         │   │                       │
│  │  │  - Sends new message to backend    │   │                       │
│  │  └────────────────┬───────────────────┘   │                       │
│  │  Better Auth session → JWT Bearer token    │                       │
│  └──────────────────┼────────────────────────┘                       │
└─────────────────────┼───────────────────────────────────────────────┘
                       │  HTTPS POST /api/{user_id}/chat
                       │  Authorization: Bearer <jwt>
                       ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    FastAPI Backend                                    │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │  POST /api/{user_id}/chat                                     │   │
│  │  1. Verify JWT (401 if invalid)                               │   │
│  │  2. Verify JWT user_id == path user_id (403 if mismatch)      │   │
│  │  3. Validate message (400/422)                                │   │
│  │  4. Load/create conversation from DB                          │   │
│  │  5. Fetch message history (last 20 for AI, all for display)   │   │
│  │  6. Run AI Agent (inject user_id server-side)                 │   │
│  │  7. Persist user msg + assistant reply atomically             │   │
│  │  8. Return assistant reply                                    │   │
│  └───────────────────────────┬──────────────────────────────────┘   │
│                               │                                      │
│  ┌────────────────────────────▼───────────────────────────────────┐  │
│  │  Agent Runner (OpenAI Agents SDK)                               │  │
│  │  - Injects conversation history as input messages              │  │
│  │  - Attaches MCPServerStdio (mcp_server.py)                     │  │
│  │  - Runs Agent.run(input=messages, context=user_id)             │  │
│  │  - Returns final text response                                 │  │
│  └───────────────────────────┬──────────────────────────────────────┘  │
└──────────────────────────────┼───────────────────────────────────────┘
                                │  stdio (MCP protocol)
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│              MCP Server (mcp_server.py — stdio)                      │
│                                                                      │
│  Tools (all enforce user isolation via user_id):                     │
│  ┌──────────────┐ ┌──────────────┐ ┌───────────────┐                │
│  │  add_task    │ │  list_tasks  │ │ complete_task  │                │
│  └──────┬───────┘ └──────┬───────┘ └───────┬────────┘               │
│         │                │                  │                        │
│  ┌──────┴───────┐ ┌──────┴───────┐          │                        │
│  │  update_task │ │  delete_task │          │                        │
│  └──────────────┘ └──────────────┘          │                        │
│                                             │                        │
│  Each tool: httpx → internal task API  ◄────┘                       │
│  (GET/POST/PUT/PATCH/DELETE /api/{user_id}/tasks/...)                │
└──────────────────────────────┬──────────────────────────────────────┘
                                │  Internal HTTP (same host)
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│              Neon PostgreSQL (SQLModel ORM)                          │
│                                                                      │
│  ┌─────────┐    ┌───────────────┐    ┌──────────────────────────┐   │
│  │  users  │───▶│ conversations │───▶│        messages          │   │
│  └─────────┘    └───────────────┘    └──────────────────────────┘   │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────┐     │
│  │  tasks  │ (existing — mutated by MCP tools via task API)   │     │
│  └────────────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Backend Service Design

### FastAPI Chat Route (`backend/routes/chat.py`)

**Responsibilities**:
1. JWT verification via `Depends(get_current_user)` — returns 401/403 before any other processing
2. Request body validation via Pydantic `ChatRequest(message: str)` with `max_length=4000`
3. Conversation lifecycle: `GET OR CREATE` conversation by `user_id`
4. History retrieval: fetch all messages ordered by `created_at ASC`; pass last 20 to agent
5. Agent invocation via `AgentRunner.run(user_id, history, message)`
6. Atomic persistence: single DB transaction inserts user message then assistant message; rollback on failure
7. Logging: `user_id`, `conversation_id`, `message_id`, `duration_ms` at INFO level

**Rate limiting**: 60 requests/user/minute via token bucket or `slowapi` (FastAPI rate limiter)

### AI Agent (`backend/agents/`)

**`todo_agent.py`** — Agent definition:
- Model: `claude-sonnet-4-6` or `gpt-4o` (configurable via `AGENT_MODEL` env var)
- System prompt: Task-focused assistant persona, instructed to use tools for all task operations and always return plain-language replies
- Tools: Attached via `MCPServerStdio` pointing to `mcp_server.py`
- Context injection: `user_id` injected into agent run context, not user message content

**`runner.py`** — Agent runner:
```python
async def run_agent(user_id: str, history: list[Message], new_message: str) -> str:
    async with MCPServerStdio(params={"command": "python", "args": ["backend/mcp_server.py"]}) as mcp:
        agent = Agent(
            name="todo-assistant",
            model=settings.AGENT_MODEL,
            instructions=SYSTEM_PROMPT,
            mcp_servers=[mcp],
        )
        input_messages = [
            *[{"role": m.role, "content": m.content} for m in history[-20:]],
            {"role": "user", "content": new_message},
        ]
        result = await Runner.run(agent, input=input_messages, context={"user_id": user_id})
        return result.final_output
```

### MCP Server (`backend/mcp_server.py`)

- Launched via stdio by the agent runner (subprocess per request or pooled)
- Each tool receives `user_id` from the agent's run context (injected server-side)
- Tools call the existing task CRUD API via `httpx.AsyncClient` with internal base URL
- User isolation enforced at two levels: tool passes `user_id` in path, task API filters by `user_id`

**Tool signature pattern**:
```python
@mcp.tool()
async def add_task(user_id: str, title: str, description: str = None) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{settings.INTERNAL_API_URL}/api/{user_id}/tasks",
            json={"title": title, "description": description},
            headers={"Authorization": f"Bearer {settings.INTERNAL_SERVICE_TOKEN}"},
        )
        resp.raise_for_status()
        return resp.json()
```

---

## MCP Server Architecture

### Tool Contracts

| Tool | Path | Method | Key Validations |
|------|------|--------|-----------------|
| `add_task` | `/api/{user_id}/tasks` | POST | `title` required; `description` optional |
| `list_tasks` | `/api/{user_id}/tasks` | GET | `include_completed` query param |
| `complete_task` | `/api/{user_id}/tasks/{task_id}/complete` | PATCH | task must exist AND belong to user |
| `update_task` | `/api/{user_id}/tasks/{task_id}` | PUT | at least one of `title`/`description` |
| `delete_task` | `/api/{user_id}/tasks/{task_id}` | DELETE | task must exist AND belong to user |

### User Isolation Enforcement

1. `user_id` is injected into each tool call from the agent's run context (server-side) — not from the user's message
2. Each tool embeds `user_id` in the URL path of the internal API call
3. The task API already filters all DB queries by `user_id` (Phase II guarantee)
4. Tasks belonging to another user return 404 from the task API → tool returns "not found" to agent
5. No cross-user task IDs are ever leaked in tool responses

---

## Database Design

### New Tables

**`conversations`**:
- `id` UUID PK
- `user_id` UUID FK → users.id, INDEX
- `created_at` TIMESTAMPTZ DEFAULT now()
- `updated_at` TIMESTAMPTZ DEFAULT now()

**`messages`**:
- `id` UUID PK
- `conversation_id` UUID FK → conversations.id, INDEX
- `role` VARCHAR(16) CHECK IN ('user', 'assistant')
- `content` TEXT NOT NULL
- `created_at` TIMESTAMPTZ DEFAULT now()
- Composite index: `(conversation_id, created_at)` for ordered history retrieval

### Migration Strategy

- Additive migrations: no existing tables modified
- Order: create `conversations` first (FK reference for `messages`)
- Rollback: drop `messages`, then drop `conversations`
- Uses Alembic or SQLModel `create_all()` for Phase III

---

## Frontend Design

### Chat Page (`frontend/app/chat/page.tsx`)

- Server component: verify Better Auth session server-side; redirect to login if unauthenticated
- On mount: call `GET /api/{user_id}/conversations/{conversation_id}/messages` to load history
- Render `<ChatInterface>` with pre-loaded message history

### ChatInterface Component

- Uses `@openai/chatkit` (or custom ChatKit components) for message list rendering and input
- Configured with custom `onSend` handler that calls `POST /api/{user_id}/chat` with JWT Bearer token
- Input disabled while awaiting response (prevent double-send)
- Empty input prevented (HTML `required` + client validation)
- Error state: display "Something went wrong. Please try again." on non-200 response

### API Client (`frontend/lib/api.ts`)

```typescript
export async function sendChatMessage(userId: string, message: string, token: string) {
  const res = await fetch(`/api/${userId}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ message }),
  });
  if (!res.ok) throw new Error(`Chat error: ${res.status}`);
  return res.json() as Promise<ChatResponse>;
}
```

---

## Security Design

| Threat | Mitigation |
|--------|-----------|
| Unauthenticated access | JWT verification before any DB/AI access; 401 returned |
| User ID mismatch (path vs JWT) | Explicit claim comparison; 403 returned |
| Prompt injection overriding user_id | `user_id` never sourced from message content; server-side injection only |
| Cross-user data access | Task API filters by user_id; MCP tools use path-embedded user_id |
| Message flooding | Rate limit: 60 req/user/min via `slowapi` |
| Oversized messages | 4000-char limit enforced in Pydantic model before AI invocation |
| Secret leakage | All keys/tokens from env vars; no hardcoding |
| Conversation cross-user | GET messages validates JWT user_id matches conversation owner |

---

## Observability

### Logging (structured JSON)

- Per request: `user_id`, `conversation_id`, `message_id`, `endpoint`, `duration_ms`, `status_code`
- Per tool call: `tool_name`, `user_id`, `outcome` (success/error), `duration_ms`
- Per error: `error_type`, `stack_trace`, `request_id`
- NOT logged: full message content beyond first 50 chars; task descriptions

### Health Checks

- `GET /health` — liveness probe (DB connection test)
- `GET /ready` — readiness (DB + MCP server reachability)

---

## Non-Functional Requirements

| NFR | Requirement | Implementation |
|-----|-------------|----------------|
| Performance | Chat p95 < 10 s | Async FastAPI + async agent runner; AI timeout = 25 s (504 on timeout) |
| Performance | History p95 < 200 ms | Indexed DB query; no AI involved |
| Reliability | Atomic persistence | SQLAlchemy async transaction; rollback on partial failure |
| Reliability | AI failure safety | Try/except around agent run; 500 returned; no DB corruption |
| Security | JWT-first | Dependency injection; runs before route handler body |
| Scalability | Stateless endpoint | No in-memory session state; all state in DB |
| Observability | Structured logs | Python `structlog` or standard logging with JSON formatter |

---

## Complexity Tracking

No constitution violations detected. All complexity is spec-mandated:

| Decision | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|--------------------------------------|
| MCP server as separate process | Spec requires MCP tool layer; OpenAI Agents SDK uses MCPServerStdio | Cannot call agent tools without MCP protocol layer |
| Atomic message persistence | FR-007/FR-008 mandate both messages store or neither | Two separate inserts risk partial conversation state |
| 20-message AI context window | Performance + cost control; full history in DB | Sending unbounded history causes latency/cost blowup |

---

## Phase Completion

This plan document covers through Phase 1 (design and contracts). Next step:

> **Run `/sp.tasks` to generate `tasks.md`** — the dependency-ordered, testable task breakdown for implementation.

📋 **Architectural decision detected**: MCP server transport (stdio subprocess vs SSE vs in-process) — tradeoffs include latency per request vs deployment complexity. Document? Run `/sp.adr mcp-server-transport-strategy`

📋 **Architectural decision detected**: AI model selection and system prompt design — affects response quality, cost, and latency SLO. Document? Run `/sp.adr ai-model-and-system-prompt-selection`
