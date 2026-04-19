# Research: Todo AI Chatbot (Phase 0)

**Branch**: `002-todo-ai-chatbot` | **Date**: 2026-03-14
**Status**: Complete — all NEEDS CLARIFICATION resolved

---

## 1. OpenAI Agents SDK + MCP Integration

**Decision**: Use `MCPServerStdio` from the `openai-agents` Python SDK to connect the MCP server.

**Rationale**: The OpenAI Agents SDK's `MCPServerStdio` class launches an MCP-protocol-compliant subprocess over stdin/stdout. This matches the spec requirement for a separate MCP server and allows the backend to spawn it on demand without requiring a persistent service. The `Runner.run()` coroutine handles the full agentic loop including tool calls.

**Pattern**:
```python
from agents import Agent, Runner
from agents.mcp import MCPServerStdio

async with MCPServerStdio(
    params={
        "command": "python",
        "args": ["-m", "backend.mcp_server"],
        "env": {"USER_ID": user_id},  # or via run context
    }
) as mcp_server:
    agent = Agent(
        name="todo-assistant",
        model=settings.AGENT_MODEL,
        instructions=SYSTEM_PROMPT,
        mcp_servers=[mcp_server],
    )
    result = await Runner.run(agent, input=input_messages)
    reply = result.final_output
```

**User ID Injection**: `user_id` is passed to MCP tools via the agent's run context using `RunContextWrapper`. The tool functions receive `ctx: RunContext[UserContext]` where `UserContext` contains `user_id`. This prevents the user's message content from overriding the session identity.

**Alternatives considered**:
- `MCPServerSse` — requires a running HTTP server; adds deployment complexity for a trusted internal boundary; rejected.
- Direct function tools (no MCP) — would bypass the spec's MCP layer requirement; rejected.

---

## 2. OpenAI ChatKit for Next.js

**Decision**: Use `@openai/chatkit` React component library configured with a custom backend transport.

**Rationale**: OpenAI ChatKit provides pre-built React components (`<ChatContainer>`, `<MessageBubble>`, `<ChatInput>`) that match the spec's UI requirements. It supports a custom `onSend` callback, allowing it to call our `POST /api/{user_id}/chat` backend instead of the OpenAI API directly.

**Key Usage**:
```tsx
import { ChatContainer } from '@openai/chatkit';

<ChatContainer
  messages={messages}
  onSend={async (content) => {
    const reply = await sendChatMessage(userId, content, token);
    return { role: 'assistant', content: reply.content };
  }}
  isLoading={isPending}
/>
```

**Alternatives considered**:
- Building a custom chat UI from scratch — unnecessary complexity when ChatKit provides the required components; rejected.
- Vercel AI SDK `useChat` — targets streaming responses; spec explicitly defers streaming to post-Phase III; rejected.

---

## 3. Better Auth + Next.js App Router Session

**Decision**: Use `better-auth` server-side session API in Next.js Server Components for authentication; pass JWT to client components via `useSession()` hook.

**Rationale**: Better Auth is already part of the Phase II stack (constitution). The App Router pattern allows server-side session verification before rendering the chat page, preventing client-side flicker. The JWT from the session is passed to the API client for Bearer token auth.

**Pattern**:
```tsx
// app/chat/page.tsx (Server Component)
import { auth } from '@/lib/auth';
import { headers } from 'next/headers';

export default async function ChatPage() {
  const session = await auth.api.getSession({ headers: headers() });
  if (!session) redirect('/login');
  return <ChatInterface userId={session.user.id} />;
}
```

**Alternatives considered**:
- Client-side only auth check — causes layout shift and requires extra round-trip; rejected.
- NextAuth.js — not part of the established stack; rejected.

---

## 4. Neon PostgreSQL + SQLModel Async

**Decision**: Use `asyncpg` driver with `SQLAlchemy` async engine, wrapped by `SQLModel` ORM models.

**Rationale**: SQLModel is the specified ORM (constitution). The async engine with `asyncpg` provides non-blocking DB access compatible with FastAPI's async request handling. Neon supports `asyncpg` connection strings.

**Connection setup**:
```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]  # postgresql+asyncpg://...
engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
```

**Alternatives considered**:
- `psycopg3` — viable but asyncpg has more mature SQLAlchemy async integration; rejected.
- Synchronous driver — would block FastAPI event loop; rejected.

---

## 5. Atomic Message Persistence

**Decision**: Add both messages to the session in a single `session.add()` → `session.commit()` block; catch exceptions and call `session.rollback()` explicitly.

**Rationale**: FR-007 and FR-008 mandate atomic persistence. The existing backend (`backend/app/database.py`) uses a custom `AsyncSessionAdapter` wrapping synchronous SQLAlchemy — a Windows greenlet compatibility workaround. This means `async with session.begin()` context manager may not be available; the pattern must use the same adapter interface as the existing `task_service.py`.

**Pattern** (aligned with existing codebase convention):
```python
async def persist_turn(
    session: AsyncSessionAdapter,
    conversation_id: UUID,
    user_text: str,
    assistant_text: str,
) -> tuple[Message, Message]:
    try:
        user_msg = Message(conversation_id=conversation_id, role="user", content=user_text)
        assistant_msg = Message(conversation_id=conversation_id, role="assistant", content=assistant_text)
        session.add(user_msg)
        session.add(assistant_msg)
        await session.commit()          # single commit point — both or neither
        await session.refresh(user_msg)
        await session.refresh(assistant_msg)
        return user_msg, assistant_msg
    except Exception:
        await session.rollback()        # explicit rollback on any failure
        raise                           # caller returns HTTP 500
```

**Important**: The `AsyncSessionAdapter` in `backend/app/database.py` is the session type injected via `Depends(get_session)`. New chat routes MUST use this same dependency — do not import SQLAlchemy's `AsyncSession` directly.

**Alternatives considered**:
- Two separate commits — violates FR-008; rejected.
- `async with session.begin()` — incompatible with the existing `AsyncSessionAdapter` wrapper; rejected.
- Database-level trigger — adds operational complexity; rejected.

---

## 6. Open Questions Resolution

| # | Question | Resolution |
|---|----------|------------|
| 1 | Multiple conversations per user? | Phase III: one per user (auto-created on first chat). Multi-conversation deferred. |
| 2 | Max tool calls per invocation? | Default OpenAI Agents SDK limit (typically 10); configurable via `max_turns` |
| 3 | Tool call metadata in reply? | No — final prose reply only (spec: FR-009 mandates human-readable reply) |
| 4 | Target AI model? | Configurable via `AGENT_MODEL` env var; default `gpt-4o-mini` for cost efficiency, upgradeable |
| 5 | 504 vs 503 on timeout? | 504 — correct semantics for gateway timeout when upstream (AI) doesn't respond in time |
| 6 | Deleted task references in history? | Left as-is (Phase III); conversation history is immutable after creation (FR spec) |

---

## 7. Technology Version Pins

| Technology | Version | Source |
|-----------|---------|--------|
| `openai-agents` | `>=0.0.3` | PyPI |
| `fastapi` | `>=0.110` | PyPI |
| `sqlmodel` | `>=0.0.16` | PyPI |
| `asyncpg` | `>=0.29` | PyPI |
| `python-jose[cryptography]` | `>=3.3` | PyPI |
| `httpx` | `>=0.27` | PyPI |
| `mcp` | `>=1.0` | PyPI |
| `next` | `16+` | npm |
| `@openai/chatkit` | latest | npm |
| `better-auth` | latest | npm |
