---
id: "002"
title: Todo AI Chatbot Dependency-Ordered Tasks
stage: tasks
date: 2026-03-14
surface: agent
model: claude-sonnet-4-6
feature: 002-todo-ai-chatbot
branch: 002-todo-ai-chatbot
user: architect
command: /sp.tasks
labels: ["tasks","planning","fastapi","mcp","openai-agents","next.js","chatbot","tdd"]
links:
  spec: specs/002-todo-ai-chatbot/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-todo-ai-chatbot/tasks.md
  - history/prompts/002-todo-ai-chatbot/002-todo-ai-chatbot-dependency-ordered-tasks.tasks.prompt.md
tests:
  - backend/tests/test_chat_endpoint.py (T015-T018 test stubs)
  - backend/tests/test_mcp_tools.py (T024-T050 test stubs)
  - backend/tests/test_user_isolation.py (T018, T050 test stubs)
  - backend/tests/test_messages_endpoint.py (T054-T055 test stubs)
  - backend/tests/test_error_paths.py (T039-T040 test stubs)
---

## Prompt

Feature branch: 002-todo-ai-chatbot
Feature spec path: specs/002-todo-ai-chatbot/spec.md
Plan path: specs/002-todo-ai-chatbot/plan.md

Generate a dependency-ordered, testable task list for implementing Phase III – Todo AI Chatbot. Follow these rules:

1. Tasks must cover frontend, backend, MCP tools, database, chat endpoint, AI agent, and authentication.
2. Respect the atomic persistence pattern using AsyncSessionAdapter as specified in research.md and data-model.md.
3. Tasks must be implementable and self-contained with clear deliverables.
4. Each task must include Title, Description, Dependencies, Priority, and Responsible component.
5. Include tests and verification steps for each task.
6. Order tasks topologically, so dependencies are satisfied before a task is implemented.
7. Include MCP tool registration, chat API route, JWT authentication, and frontend UI tasks.

## Response snapshot

Generated `specs/002-todo-ai-chatbot/tasks.md` — 70 tasks across 11 phases:

**Phase 1: Setup (T001–T004)** — directory structure, Python deps (openai-agents, mcp, httpx, slowapi), npm deps (@openai/chatkit), env vars

**Phase 2: Foundational (T005–T014)** — Conversation + Message SQLModel models, DB migration with indexes, ChatRequest/ChatResponse schemas, MessageResponse schemas, AI Agent definition (SYSTEM_PROMPT), MCP server entry point, Agent Runner (MCPServerStdio + 20-msg cap + timeout), conversation service helpers, structured logging

**Phase 3: US8 – Security + Core Chat Endpoint (T015–T023)** — JWT auth tests (401/403/200), user isolation test, get_current_user dependency, user_id mismatch check, full POST /api/{user_id}/chat route, atomic persist_turn using AsyncSessionAdapter, route registration + slowapi rate limiting

**Phase 4: US1 – Add Task (T024–T028)** — integration tests, add_task MCP tool (httpx → task API), registration, smoke test

**Phase 5: US2 – List Tasks (T029–T033)** — integration tests, list_tasks MCP tool, registration, smoke test

**Phase 6: US3 – Complete Task (T034–T038)** — integration tests, complete_task MCP tool (success/already-done/not-found), registration, smoke test

**Phase 7: US7 – Error Responses (T039–T043)** — error path tests, runner try/except with graceful fallback, global HTTP exception handlers, system prompt error translation instruction

**Phase 8: US4 – Update Task (T044–T048)** — integration tests, update_task MCP tool (at-least-one-field validation), registration, smoke test

**Phase 9: US5 – Delete Task (T049–T053)** — integration tests, delete_task MCP tool, cross-user isolation test, registration, all-5-tools verification

**Phase 10: US6 – History + Frontend (T054–T063)** — GET messages endpoint tests, GET messages route, messages route registration, API client functions (fetchMessageHistory + sendChatMessage), Chat page server component (Better Auth session check), MessageList component, ChatInterface component (ChatKit + mount-load + submit), page wiring, E2E manual verification

**Phase 11: Polish (T064–T070)** — AI context window cap verification, per-tool logging, conversation.updated_at update in persist_turn, health endpoint, quickstart smoke tests, user isolation validation, secrets/env audit

MVP scope: Phases 1–4 (T001–T028) — user can add tasks via natural language chat.

## Outcome

- ✅ Impact: 70 tasks, 11 phases, all 8 user stories covered with independent test criteria
- 🧪 Tests: 12 test files/suites defined with ⚠️ TDD gates (fail-first requirement)
- 📁 Files: tasks.md created at specs/002-todo-ai-chatbot/tasks.md
- 🔁 Next prompts: Run `/sp.implement` to execute tasks in order
- 🧠 Reflection: US8 (security) placed as its own phase before US1–US5 so chat endpoint security is verifiable before any MCP tools are wired

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): Format validation — all 70 tasks follow `- [ ] T### [P?] [US#?] description — file/path` format
- Prompt variant (if applicable): first run
- Next experiment: validate that parallel execution of US1/US2/US3 in Phases 4–6 completes without race conditions on mcp_server.py tool registration
