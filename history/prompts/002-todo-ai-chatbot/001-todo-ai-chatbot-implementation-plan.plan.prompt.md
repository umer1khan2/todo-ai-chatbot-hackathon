---
id: "001"
title: Todo AI Chatbot Implementation Plan
stage: plan
date: 2026-03-14
surface: agent
model: claude-sonnet-4-6
feature: 002-todo-ai-chatbot
branch: 002-todo-ai-chatbot
user: architect
command: /sp.plan
labels: ["planning","architecture","fastapi","openai-agents","mcp","next.js","chatbot"]
links:
  spec: specs/002-todo-ai-chatbot/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-todo-ai-chatbot/plan.md
  - specs/002-todo-ai-chatbot/research.md
  - specs/002-todo-ai-chatbot/data-model.md
  - specs/002-todo-ai-chatbot/quickstart.md
  - specs/002-todo-ai-chatbot/contracts/chat-api.yaml
  - specs/002-todo-ai-chatbot/contracts/mcp-tools.md
  - history/prompts/002-todo-ai-chatbot/001-todo-ai-chatbot-implementation-plan.plan.prompt.md
tests:
  - none (plan phase — no tests run)
---

## Prompt

Generate a complete implementation plan for the Phase III Todo AI Chatbot based on the approved specification in specs/002-todo-ai-chatbot/spec.md.

The plan must transform the specification into a production-ready architecture and implementation strategy using Spec-Kit Plus conventions.

System architecture requirements:

Frontend
- Next.js (App Router)
- OpenAI ChatKit for chat interface
- Authenticated session using Better Auth
- Chat page connected to backend chat endpoint

Backend
- FastAPI
- OpenAI Agents SDK
- REST endpoint: POST /api/{user_id}/chat
- Responsible for running the AI agent and handling conversation state

MCP Server
- Separate MCP server exposing tools
- Tools:
  - add_task
  - list_tasks
  - complete_task
  - update_task
  - delete_task
- Each tool must enforce strict user isolation via user_id

Database
- Neon PostgreSQL
- SQLModel ORM
- Tables:
  - users
  - tasks
  - conversations
  - messages

Chat Processing Flow

1. User sends message from ChatKit UI
2. Request hits FastAPI POST /api/{user_id}/chat
3. Backend loads conversation history from database
4. AI Agent processes message
5. Agent calls MCP tools if required
6. Tool results are returned to the agent
7. Agent generates assistant response
8. Messages are stored atomically in the database
9. Response returned to frontend

## Response snapshot

Generated complete implementation plan artifacts for the Phase III Todo AI Chatbot:

**plan.md** — Full architecture plan including:
- System component diagram (Frontend → FastAPI → Agent Runner → MCP Server → Neon DB)
- Full source code directory structure (backend/, frontend/, mcp_tools/)
- Backend service design with JWT-first security model
- AI Agent design using OpenAI Agents SDK with MCPServerStdio
- MCP server architecture with 5 tools enforcing user isolation
- Database design (conversations + messages tables)
- Frontend design (Next.js App Router + ChatKit)
- Security threat model and mitigations
- Observability requirements
- Two ADR suggestions identified

**research.md** — Phase 0 research resolving all unknowns:
- OpenAI Agents SDK + MCPServerStdio integration pattern
- OpenAI ChatKit configuration for custom backend
- Better Auth + Next.js App Router session pattern
- Neon PostgreSQL + asyncpg + SQLModel async setup
- Atomic message persistence pattern with SQLAlchemy transactions
- 6 open questions resolved (one conversation per user, 504 on timeout, etc.)

**data-model.md** — Phase 1 data model:
- Conversation and Message SQLModel definitions with full field specs
- Index definitions for p95 < 200ms SLO
- Forward + rollback migration SQL
- Pydantic response schemas
- Query pattern implementations

**contracts/chat-api.yaml** — OpenAPI 3.1 spec for:
- POST /api/{user_id}/chat
- GET /api/{user_id}/conversations/{conversation_id}/messages

**contracts/mcp-tools.md** — Internal MCP tool contracts for all 5 tools with input/output schemas and error taxonomy.

**quickstart.md** — Developer setup guide covering env vars, migration, local run, and curl-based smoke tests.

## Outcome

- ✅ Impact: Complete Phase 1 plan ready; architecture fully specified; all NEEDS CLARIFICATION resolved
- 🧪 Tests: No tests run (plan phase)
- 📁 Files: 6 new artifacts created under specs/002-todo-ai-chatbot/
- 🔁 Next prompts: Run `/sp.tasks` to generate dependency-ordered testable tasks.md
- 🧠 Reflection: MCP stdio transport decision and AI model selection identified as ADR candidates

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): Constitution Check — all 5 principles PASS
- Prompt variant (if applicable): first run
- Next experiment: run /sp.tasks and validate task ordering matches component dependency graph
