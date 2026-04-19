# Tasks: Todo AI Chatbot (Phase III)

**Branch**: `002-todo-ai-chatbot`
**Input**: `specs/002-todo-ai-chatbot/plan.md`, `spec.md`, `data-model.md`, `contracts/`, `research.md`
**Total tasks**: 70 | **Phases**: 11 | **MVP scope**: Phases 1–4 (US8 + US1 first functional chat turn)

## Format: `- [ ] [ID] [P?] [Story?] Description — file/path`

- **[P]**: Parallelizable (different files, no dependency on in-progress task)
- **[US#]**: User story this task belongs to (from spec.md)
- Tests marked ⚠️ must FAIL before implementation begins

---

## Phase 1: Setup

**Purpose**: Create project structure and install all new Phase III dependencies.

- [ ] T001 Create backend subdirectory structure: `backend/models/`, `backend/routes/`, `backend/agents/`, `backend/mcp_tools/`, `backend/middleware/` — verify with `ls backend/`
- [ ] T002 Add Phase III Python dependencies to `backend/requirements.txt`: `openai-agents>=0.0.3`, `mcp>=1.0`, `httpx>=0.27`, `slowapi>=0.1.9`
- [ ] T003 [P] Add Phase III npm dependency to `frontend/package.json`: `@openai/chatkit` — run `npm install` in `frontend/`
- [ ] T004 [P] Add new environment variables to `backend/.env.example`: `OPENAI_API_KEY`, `AGENT_MODEL=gpt-4o-mini`, `AGENT_TIMEOUT_SECONDS=25`, `INTERNAL_API_URL`, `INTERNAL_SERVICE_TOKEN`, `RATE_LIMIT_PER_MINUTE=60` — verify all vars documented

**Checkpoint**: `pip install -r backend/requirements.txt` and `npm install` succeed with no errors.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that ALL user story phases depend on. No chat story work begins until this phase is complete.

**⚠️ CRITICAL**: All foundational tasks must be verified before any Phase 3+ work starts.

- [ ] T005 Create `Conversation` SQLModel in `backend/models/conversation.py` — fields: `id` (UUID PK), `user_id` (UUID FK→users.id, INDEX), `created_at`, `updated_at`; verify: `python -c "from models.conversation import Conversation; print(Conversation.__tablename__)"`
- [ ] T006 Create `Message` SQLModel in `backend/models/message.py` — fields: `id` (UUID PK), `conversation_id` (UUID FK→conversations.id, INDEX), `role` (VARCHAR(16) CHECK IN ('user','assistant')), `content` (TEXT), `created_at`; verify: `python -c "from models.message import Message; print(Message.__tablename__)"`
- [ ] T007 Create DB migration for `conversations` and `messages` tables in `backend/alembic/versions/` (or extend `backend/database.py` `create_all()`) — indexes: `idx_conversations_user_id`, `idx_messages_conversation_id`, `idx_messages_conversation_created`; verify: migration runs without error and both tables appear in Neon console
- [ ] T008 [P] Create `ChatRequest` and `ChatResponse` Pydantic schemas in `backend/routes/chat.py` — `ChatRequest`: `message: str` (min_length=1, max_length=4000); `ChatResponse`: `conversation_id`, `message_id`, `role: Literal["assistant"]`, `content`, `created_at`; verify: `python -c "from routes.chat import ChatRequest; ChatRequest(message='hi')"`
- [ ] T009 [P] Create `MessageResponse` and `MessageHistoryResponse` Pydantic schemas in `backend/routes/messages.py` — `MessageResponse`: `message_id`, `role`, `content`, `created_at`; verify schemas import cleanly
- [ ] T010 [P] Create AI Agent definition in `backend/agents/todo_agent.py` — define `SYSTEM_PROMPT` (task-focused assistant, always use tools for task ops, always reply in plain language), read model from `settings.AGENT_MODEL`; verify: `python -c "from agents.todo_agent import SYSTEM_PROMPT; print(len(SYSTEM_PROMPT) > 50)"`
- [ ] T011 Create MCP server entry point in `backend/mcp_server.py` — instantiate `FastMCP("todo-mcp")` or `mcp.Server("todo-mcp")` with stdio transport; register zero tools initially (tools added per story); verify: `python backend/mcp_server.py --help` exits cleanly without import errors
- [ ] T012 Create Agent Runner in `backend/agents/runner.py` — function `run_agent(user_id, history, new_message) -> str` using `MCPServerStdio` pointing to `backend/mcp_server.py`; inject `user_id` via run context (never from message); cap history at last 20 messages; wrap with `asyncio.wait_for(timeout=AGENT_TIMEOUT_SECONDS)` raising `asyncio.TimeoutError` on breach; verify: unit-testable stub returns `"stub reply"` before AI wired
- [ ] T013 [P] Create conversation service helpers in `backend/routes/chat.py` — `get_or_create_conversation(session, user_id)` and `get_messages(session, conversation_id)` using `AsyncSessionAdapter` (from `backend/app/database.py` pattern); verify: functions importable and type-annotated correctly
- [ ] T014 [P] Create structured request logging in `backend/middleware/logging.py` — log `user_id`, `conversation_id`, `message_id`, `endpoint`, `duration_ms`, `status_code` per request; verify: middleware registers without error in `backend/main.py`

**Checkpoint**: All models import cleanly, DB tables exist, agent runner returns stub, MCP server starts without error.

---

## Phase 3: US8 – User Isolation Security + Core Chat Endpoint (Priority: P0) 🎯 MVP Gateway

**Goal**: Secure `POST /api/{user_id}/chat` endpoint with JWT-first auth, user_id mismatch protection, atomic message persistence, and full agent invocation pipeline.

**Independent Test**: Send a `POST /api/{user_id}/chat` with a valid JWT matching the path `user_id` → receive a valid `ChatResponse`. Send with mismatched `user_id` → receive HTTP 403. Send with no token → receive HTTP 401.

### Tests for US8

- [ ] T015 [P] [US8] Write integration test: valid JWT + matching user_id → 200 ChatResponse — `backend/tests/test_chat_endpoint.py`; ⚠️ must FAIL before T021 is implemented
- [ ] T016 [P] [US8] Write integration test: valid JWT + mismatched user_id → 403 — `backend/tests/test_chat_endpoint.py`; ⚠️ must FAIL before T021
- [ ] T017 [P] [US8] Write integration test: missing/invalid JWT → 401 — `backend/tests/test_chat_endpoint.py`; ⚠️ must FAIL before T021
- [ ] T018 [P] [US8] Write integration test: MCP tool called with injected user_id never uses message-body user_id — `backend/tests/test_user_isolation.py`; ⚠️ must FAIL before T023

### Implementation for US8

- [ ] T019 [US8] Implement JWT auth dependency `get_current_user(token)` in `backend/middleware/auth.py` — verify token signature, check expiry, extract `user_id` claim; return 401 on invalid/missing token; verify: `pytest backend/tests/test_chat_endpoint.py::test_missing_jwt` passes
- [ ] T020 [US8] Implement user_id mismatch check in `backend/routes/chat.py` — compare `current_user.id` (from JWT) vs `user_id` path param; raise HTTP 403 if mismatch; verify: `pytest backend/tests/test_chat_endpoint.py::test_mismatched_user_id` passes
- [ ] T021 [US8] Implement `POST /api/{user_id}/chat` full route in `backend/routes/chat.py` — wire: auth dependency → mismatch check → validate ChatRequest → get_or_create_conversation → get_messages → run_agent → persist_turn → return ChatResponse; HTTP 504 on `asyncio.TimeoutError`; HTTP 500 on all other agent/DB errors
- [ ] T022 [US8] Implement atomic `persist_turn(session, conversation_id, user_text, assistant_text)` in `backend/routes/chat.py` using `AsyncSessionAdapter` pattern — single `session.commit()` for both messages; explicit `session.rollback()` in except; raise on failure (caller returns 500); verify: `pytest backend/tests/test_chat_endpoint.py` all pass
- [ ] T023 [US8] Register chat route in `backend/main.py` — `app.include_router(chat_router, prefix="/api")`; add `slowapi` rate limiter: 60 req/user/min on the chat route; verify: `uvicorn backend.main:app --reload` starts, `POST /api/test-uuid/chat` returns 401

**Checkpoint**: `pytest backend/tests/test_chat_endpoint.py backend/tests/test_user_isolation.py` — all pass. 401, 403, 200 paths verified.

---

## Phase 4: US1 – Add Task via Natural Language (Priority: P0)

**Goal**: User sends "Add a task to buy groceries" and the task is created in the database with a human-readable confirmation reply.

**Independent Test**: Seed a user, send `POST /api/{user_id}/chat` with `{"message": "Add a task to buy groceries"}`, verify: (1) reply contains task title confirmation, (2) `GET /api/{user_id}/tasks` lists the new task.

### Tests for US1

- [ ] T024 [P] [US1] Write integration test: chat message with add intent → task created in DB and reply confirms title — `backend/tests/test_mcp_tools.py`; ⚠️ must FAIL before T026
- [ ] T025 [P] [US1] Write integration test: ambiguous add message (no title) → assistant asks clarifying question — `backend/tests/test_mcp_tools.py`; ⚠️ must FAIL before T026

### Implementation for US1

- [ ] T026 [US1] Implement `add_task` MCP tool in `backend/mcp_tools/add_task.py` — inputs: `user_id` (from agent context), `title` (required), `description` (optional); call `POST {INTERNAL_API_URL}/api/{user_id}/tasks` via `httpx.AsyncClient` with `INTERNAL_SERVICE_TOKEN`; return created task object or `{"error": "creation_failed", ...}` on non-2xx; verify: unit test with httpx mock
- [ ] T027 [US1] Register `add_task` in `backend/mcp_server.py` — import and decorate with `@mcp.tool()`; verify: MCP server starts and lists `add_task` in tool registry
- [ ] T028 [US1] Smoke test end-to-end: `POST /api/{user_id}/chat {"message": "Add a task to buy groceries"}` → reply contains "buy groceries", `GET /api/{user_id}/tasks` shows the new task; verify: `pytest backend/tests/test_mcp_tools.py::test_add_task_via_chat` passes

**Checkpoint**: US1 fully functional. User can add tasks via natural language. Database reflects the new task.

---

## Phase 5: US2 – List Tasks via Chat (Priority: P0)

**Goal**: User asks "What are my tasks?" and the assistant returns a readable list of all incomplete tasks.

**Independent Test**: Seed two tasks via the task API, then `POST /api/{user_id}/chat {"message": "What are my tasks?"}` → reply names both tasks.

### Tests for US2

- [ ] T029 [P] [US2] Write integration test: user with 3 tasks asks to list → reply names all 3 — `backend/tests/test_mcp_tools.py`; ⚠️ must FAIL before T031
- [ ] T030 [P] [US2] Write integration test: user with no tasks asks to list → reply says task list is empty — `backend/tests/test_mcp_tools.py`; ⚠️ must FAIL before T031

### Implementation for US2

- [ ] T031 [US2] Implement `list_tasks` MCP tool in `backend/mcp_tools/list_tasks.py` — inputs: `user_id` (from context), `include_completed` (bool, default false); call `GET {INTERNAL_API_URL}/api/{user_id}/tasks?include_completed={bool}` via httpx; return array of task objects (empty array if none); verify: unit test with httpx mock returns correct list
- [ ] T032 [US2] Register `list_tasks` in `backend/mcp_server.py` — verify MCP tool registry now shows both `add_task` and `list_tasks`
- [ ] T033 [US2] Smoke test: `POST /api/{user_id}/chat {"message": "What are my tasks?"}` with seeded tasks → reply lists correct tasks; verify: `pytest backend/tests/test_mcp_tools.py::test_list_tasks_via_chat` passes

**Checkpoint**: US2 functional. Listing works independently of add-task flow.

---

## Phase 6: US3 – Complete a Task via Chat (Priority: P0)

**Goal**: User says "Mark buy groceries as done" and the task's `completed` flag is set to `true`.

**Independent Test**: Seed a task via the task API, send complete intent via chat, verify `completed: true` on `GET /api/{user_id}/tasks/{task_id}`.

### Tests for US3

- [ ] T034 [P] [US3] Write integration test: complete intent on existing task → `completed: true` in DB, reply confirms — `backend/tests/test_mcp_tools.py`; ⚠️ must FAIL before T036
- [ ] T035 [P] [US3] Write integration test: complete intent on already-completed task → assistant informs already done — `backend/tests/test_mcp_tools.py`; ⚠️ must FAIL before T036

### Implementation for US3

- [ ] T036 [US3] Implement `complete_task` MCP tool in `backend/mcp_tools/complete_task.py` — inputs: `user_id` (from context), `task_id`; call `PATCH {INTERNAL_API_URL}/api/{user_id}/tasks/{task_id}/complete` via httpx; return updated task on 200; return `{"error": "not_found"}` on 404; return `{"error": "already_completed"}` on 409; verify: unit test covers all three cases
- [ ] T037 [US3] Register `complete_task` in `backend/mcp_server.py` — verify MCP tool registry shows all three registered tools
- [ ] T038 [US3] Smoke test: seed task, POST chat "Mark buy groceries as done" → reply confirms, task.completed=true via GET task; verify: `pytest backend/tests/test_mcp_tools.py::test_complete_task_via_chat` passes

**Checkpoint**: US3 functional. All three P0 tool stories (add, list, complete) now working.

---

## Phase 7: US7 – Human-Readable Error Responses (Priority: P0)

**Goal**: Every error path (tool failure, unknown intent, auth failure, timeout) produces a plain-language assistant reply with no raw JSON, stack traces, or error codes visible to the user.

**Independent Test**: Trigger each error condition (404 from tool, auth failure, AI timeout, unknown intent message), verify replies are readable prose with no technical artifacts.

### Tests for US7

- [ ] T039 [P] [US7] Write integration test: tool returns not_found → reply is human-readable "task not found" message (no JSON, no stack trace) — `backend/tests/test_error_paths.py`; ⚠️ must FAIL before T041
- [ ] T040 [P] [US7] Write integration test: agent cannot determine intent → reply asks user to rephrase — `backend/tests/test_error_paths.py`; ⚠️ must FAIL before T041

### Implementation for US7

- [ ] T041 [US7] Add `try/except` around `Runner.run()` in `backend/agents/runner.py` — on `asyncio.TimeoutError` raise HTTP 504; on any other exception return graceful fallback string: `"I'm having trouble processing your request right now. Please try again."` (never re-raise raw exception to caller); verify: runner returns fallback string when agent raises
- [ ] T042 [US7] Add global FastAPI exception handlers in `backend/main.py` — HTTP 401: `{"detail": "Authentication required"}`, HTTP 403: `{"detail": "Access denied"}`, HTTP 422: `{"detail": "Invalid request format"}`, HTTP 429: `{"detail": "Too many requests. Please wait before sending another message."}`, HTTP 500: `{"detail": "Something went wrong. Please try again."}`, HTTP 504: `{"detail": "The assistant took too long to respond. Please try again."}`; verify: each handler returns correct status code and JSON body
- [ ] T043 [US7] Verify system prompt instructs agent to translate all tool errors to plain language in `backend/agents/todo_agent.py` — add explicit instruction: "When a tool returns an error, explain it to the user in plain English. Never include raw JSON, error codes, or technical details in your reply."; verify: `pytest backend/tests/test_error_paths.py` all pass

**Checkpoint**: All P0 user stories functional. Error paths produce readable responses. System is minimally viable.

---

## Phase 8: US4 – Update a Task via Chat (Priority: P1)

**Goal**: User says "Rename buy groceries to buy organic groceries" and the task title is updated.

**Independent Test**: Seed a task via task API, send update intent via chat, verify new title in `GET /api/{user_id}/tasks/{task_id}`.

### Tests for US4

- [ ] T044 [P] [US4] Write integration test: update title intent → task.title updated in DB, reply confirms new title — `backend/tests/test_mcp_tools.py`; ⚠️ must FAIL before T046
- [ ] T045 [P] [US4] Write integration test: update referencing nonexistent task → reply informs not found and lists available tasks — `backend/tests/test_mcp_tools.py`; ⚠️ must FAIL before T046

### Implementation for US4

- [ ] T046 [US4] Implement `update_task` MCP tool in `backend/mcp_tools/update_task.py` — inputs: `user_id` (from context), `task_id`, `title` (optional), `description` (optional, at least one required); validate at least one field present before HTTP call; call `PUT {INTERNAL_API_URL}/api/{user_id}/tasks/{task_id}` via httpx; return updated task or `{"error": "not_found"}` on 404; return `{"error": "invalid_input"}` if neither title nor description provided; verify: unit test covers all three outcomes
- [ ] T047 [US4] Register `update_task` in `backend/mcp_server.py` — verify MCP tool registry shows four tools
- [ ] T048 [US4] Smoke test: seed task, POST chat "Rename buy groceries to buy organic groceries" → reply confirms new title, GET task shows updated title; verify: `pytest backend/tests/test_mcp_tools.py::test_update_task_via_chat` passes

**Checkpoint**: US4 functional. Full task CRUD minus delete now works through chat.

---

## Phase 9: US5 – Delete a Task via Chat (Priority: P1)

**Goal**: User says "Delete buy groceries" and the task is permanently removed.

**Independent Test**: Seed a task, send delete intent via chat, verify `GET /api/{user_id}/tasks/{task_id}` returns 404.

### Tests for US5

- [ ] T049 [P] [US5] Write integration test: delete intent on existing task → task deleted from DB, reply confirms — `backend/tests/test_mcp_tools.py`; ⚠️ must FAIL before T051
- [ ] T050 [P] [US5] Write integration test: delete intent on another user's task → reply says not found, other user's task untouched — `backend/tests/test_user_isolation.py`; ⚠️ must FAIL before T051

### Implementation for US5

- [ ] T051 [US5] Implement `delete_task` MCP tool in `backend/mcp_tools/delete_task.py` — inputs: `user_id` (from context), `task_id`; call `DELETE {INTERNAL_API_URL}/api/{user_id}/tasks/{task_id}` via httpx; return `{"deleted": true, "task_id": task_id}` on 200/204; return `{"error": "not_found"}` on 404; verify: unit test covers success + not_found cases
- [ ] T052 [US5] Register `delete_task` in `backend/mcp_server.py` — verify all five MCP tools (add, list, complete, update, delete) now registered; run `python backend/mcp_server.py` and confirm tool list output
- [ ] T053 [US5] Smoke test: seed task, POST chat "Delete buy groceries" → reply confirms deletion, GET task returns 404; verify: `pytest backend/tests/test_mcp_tools.py::test_delete_task_via_chat` passes

**Checkpoint**: Full CRUD over chat complete. All five MCP tools operational.

---

## Phase 10: US6 – Persistent Conversation History (Priority: P1)

**Goal**: User closes and reopens the chat — all previous messages and assistant replies are displayed in chronological order.

**Independent Test**: Send 5 messages in a session. Close browser tab. Reload chat page. All 5 user messages and 5 assistant replies appear in correct order. Second user sees only their own messages.

### Tests for US6

- [ ] T054 [P] [US6] Write integration test: GET messages endpoint returns all conversation messages in created_at order — `backend/tests/test_messages_endpoint.py`; ⚠️ must FAIL before T056
- [ ] T055 [P] [US6] Write integration test: GET messages for conversation owned by different user → 403 — `backend/tests/test_messages_endpoint.py`; ⚠️ must FAIL before T056

### Implementation for US6 — Backend

- [ ] T056 [US6] Implement `GET /api/{user_id}/conversations/{conversation_id}/messages` in `backend/routes/messages.py` — auth dependency (401); user_id mismatch check (403); verify conversation.user_id == current_user.id (403 if not); fetch messages ordered by `created_at ASC`; return `MessageHistoryResponse`; verify: `pytest backend/tests/test_messages_endpoint.py` all pass
- [ ] T057 [US6] Register messages route in `backend/main.py` — `app.include_router(messages_router, prefix="/api")`; verify: `GET /api/{user_id}/conversations/{conv_id}/messages` returns 401 on unauthenticated request

### Implementation for US6 — Frontend

- [ ] T058 [US6] Create `sendChatMessage` and `fetchMessageHistory` typed fetch functions in `frontend/lib/api.ts` — `sendChatMessage(userId, message, token): Promise<ChatResponse>`; `fetchMessageHistory(userId, conversationId, token): Promise<MessageHistoryResponse>`; both add `Authorization: Bearer {token}` header; verify: TypeScript compiles with no errors
- [ ] T059 [US6] Create Chat page server component in `frontend/app/chat/page.tsx` — verify Better Auth session server-side (`auth.api.getSession({ headers: headers() })`); redirect to `/login` if no session; pass `userId` and `token` as props to `ChatInterface`; verify: unauthenticated request to `/chat` redirects to `/login`
- [ ] T060 [P] [US6] Create `MessageList` component in `frontend/components/chat/MessageList.tsx` — renders ordered array of `{role, content, created_at}` messages; user messages right-aligned, assistant messages left-aligned (Tailwind); verify: renders correctly with mock data in isolation
- [ ] T061 [US6] Create `ChatInterface` component in `frontend/components/chat/ChatInterface.tsx` — on mount: call `fetchMessageHistory` and populate message list; on submit: call `sendChatMessage`, append user message optimistically, append assistant reply on response; disable input while `isPending`; prevent empty submission; display "Something went wrong. Please try again." on non-200; use `@openai/chatkit` `ChatContainer` (or equivalent) for UI shell; verify: compiles, renders empty state without error
- [ ] T062 [US6] Wire `ChatInterface` into `frontend/app/chat/page.tsx` — pass `userId` + `token` to `ChatInterface`; verify: full page renders with history loaded, new message submitted and reply displayed without page reload
- [ ] T063 [US6] Manual E2E verification: send 3 messages, close tab, reopen, confirm all 6 messages (3 user + 3 assistant) appear in order; confirm second user login shows only their own conversation

**Checkpoint**: Full Phase III feature complete. Conversation history persists across sessions. Chat UI operational.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Hardening, observability, and final validation across all stories.

- [ ] T064 [P] Verify AI context window cap: `run_agent()` in `backend/agents/runner.py` passes only last 20 messages to agent (full history still stored and returned to frontend); add assertion in runner unit test
- [ ] T065 [P] Add per-tool-call structured logging in each `backend/mcp_tools/*.py` — log: `tool_name`, `user_id`, `outcome` (success/error), `duration_ms`; verify logs appear in stdout on tool invocation
- [ ] T066 [P] Add `conversation.updated_at` update on each new message persist in `backend/routes/chat.py` — include `UPDATE conversations SET updated_at = now() WHERE id = {conversation_id}` inside the same `persist_turn` transaction; verify: `updated_at` increments after each chat turn
- [ ] T067 Add `GET /health` liveness endpoint to `backend/main.py` — test DB connection (`SELECT 1`), return `{"status": "ok"}` on success, `{"status": "degraded", "error": "..."}` on failure; verify: `curl localhost:8000/health` returns 200
- [ ] T068 [P] Run `quickstart.md` smoke test sequence end-to-end — execute all `curl` commands from `specs/002-todo-ai-chatbot/quickstart.md`; verify all expected responses match; document any deviations
- [ ] T069 [P] Validate user isolation boundary: POST chat message containing another user's task ID → tool returns not_found, no cross-user data in reply; verify: `pytest backend/tests/test_user_isolation.py` all pass
- [ ] T070 Final review: confirm no hardcoded secrets in any new file (`grep -r "sk-" backend/`); confirm all new env vars are in `.env.example`; confirm all Phase III endpoints appear in `contracts/chat-api.yaml`

**Checkpoint**: System production-ready. All 8 user stories independently verified. No hardcoded secrets.

---

## Dependencies & Execution Order

### Phase Dependencies

```
Phase 1 (Setup)
    └── Phase 2 (Foundational) ← BLOCKS ALL STORY PHASES
            ├── Phase 3 (US8 — Chat endpoint + security) ← BLOCKS Phases 4–9
            │       ├── Phase 4 (US1 — Add task)
            │       ├── Phase 5 (US2 — List tasks)      ← independent of US1
            │       ├── Phase 6 (US3 — Complete task)   ← independent of US1/US2
            │       ├── Phase 7 (US7 — Error responses) ← depends on US1–US3 for test coverage
            │       ├── Phase 8 (US4 — Update task)     ← independent of US1–US3
            │       └── Phase 9 (US5 — Delete task)     ← independent of US1–US4
            └── Phase 10 (US6 — History + Frontend) ← depends on Phase 3 (chat endpoint)
Phase 11 (Polish) ← depends on all story phases
```

### User Story Dependencies

| Story | Phase | Priority | Depends On | Independently Testable? |
|-------|-------|----------|------------|------------------------|
| US8 (Security) | 3 | P0 | Phase 2 | Yes — 401/403 paths verifiable without MCP tools |
| US1 (Add task) | 4 | P0 | Phase 3 | Yes — seed user, chat add, verify DB |
| US2 (List tasks) | 5 | P0 | Phase 3 | Yes — seed tasks via API, list via chat |
| US3 (Complete task) | 6 | P0 | Phase 3 | Yes — seed task via API, complete via chat |
| US7 (Errors) | 7 | P0 | Phase 3 + tools | Yes — trigger each error condition |
| US4 (Update task) | 8 | P1 | Phase 3 | Yes — seed task, update via chat |
| US5 (Delete task) | 9 | P1 | Phase 3 | Yes — seed task, delete via chat, verify 404 |
| US6 (History) | 10 | P1 | Phase 3 | Yes — verify GET messages + reload chat page |

### Within-Story Task Order

For every story phase:
1. Tests (⚠️ write first, verify FAIL)
2. MCP Tool implementation
3. MCP Tool registration in `mcp_server.py`
4. Route/integration wiring (if applicable)
5. Smoke test / `pytest` verification

---

## Parallel Execution Examples

### Phase 2 — Run in parallel

```bash
# These tasks touch different files — launch simultaneously:
T005  backend/models/conversation.py
T006  backend/models/message.py
T008  backend/routes/chat.py (schemas only)
T009  backend/routes/messages.py (schemas only)
T010  backend/agents/todo_agent.py
T011  backend/mcp_server.py
T014  backend/middleware/logging.py
```

### Phase 3 — Write all tests in parallel, then implement

```bash
# Tests (parallel):
T015  test_chat_endpoint.py::valid_jwt
T016  test_chat_endpoint.py::mismatched_user
T017  test_chat_endpoint.py::missing_jwt
T018  test_user_isolation.py

# Implementation (sequential after T019):
T019 → T020 → T021 → T022 → T023
```

### Phases 4–6 — After Phase 3 checkpoint, run US1/US2/US3 in parallel across team

```bash
# Developer A: Phase 4 (US1)   T024 T025 → T026 → T027 → T028
# Developer B: Phase 5 (US2)   T029 T030 → T031 → T032 → T033
# Developer C: Phase 6 (US3)   T034 T035 → T036 → T037 → T038
```

---

## Implementation Strategy

### MVP Scope (Phases 1–4 only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (database, models, agent skeleton, MCP stub)
3. Complete Phase 3: US8 (secure chat endpoint — no MCP tools yet, stub reply)
4. Complete Phase 4: US1 (add_task tool — first real end-to-end chat turn)
5. **STOP and VALIDATE**: User can add a task by chatting. Demonstrate MVP.

### Incremental Delivery

```
MVP:        Phases 1–4 → add task via chat ✓
+List:      Phase 5    → list tasks via chat ✓
+Complete:  Phase 6    → complete task via chat ✓
+Errors:    Phase 7    → all error paths hardened ✓  ← demo-ready P0 slice
+Update:    Phase 8    → update task via chat ✓
+Delete:    Phase 9    → delete task via chat ✓
+History:   Phase 10   → persistent history + frontend UI ✓
+Polish:    Phase 11   → production-ready ✓
```

---

## Task Count Summary

| Phase | Story | Tasks | Priority |
|-------|-------|-------|----------|
| 1: Setup | — | T001–T004 | — |
| 2: Foundational | — | T005–T014 | — |
| 3: Core Endpoint | US8 | T015–T023 | P0 |
| 4: Add Task | US1 | T024–T028 | P0 |
| 5: List Tasks | US2 | T029–T033 | P0 |
| 6: Complete Task | US3 | T034–T038 | P0 |
| 7: Error Responses | US7 | T039–T043 | P0 |
| 8: Update Task | US4 | T044–T048 | P1 |
| 9: Delete Task | US5 | T049–T053 | P1 |
| 10: History + UI | US6 | T054–T063 | P1 |
| 11: Polish | — | T064–T070 | — |
| **Total** | | **70 tasks** | |

---

## Notes

- `[P]` tasks touch different files — safe to run simultaneously
- Test tasks marked ⚠️ must FAIL before implementation (TDD gate)
- Each story phase ends with a `pytest` verification step — do not skip
- `AsyncSessionAdapter` (from `backend/app/database.py`) is the ONLY session type for new chat/message routes — never import SQLAlchemy `AsyncSession` directly
- `user_id` is ALWAYS sourced from the verified JWT claim, injected via agent run context — never from message content or request body
- MCP server (`backend/mcp_server.py`) grows incrementally: one tool registration per story phase
- Commit after each task or logical group (T-ID in commit message for traceability)
