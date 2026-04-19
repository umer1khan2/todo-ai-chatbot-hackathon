---
name: project_constitution
description: Core project principles, technology stack, API standards, and spec conventions for this codebase
type: project
---

Project: Hackathon Todo (Phase II constitution, Phase III in progress)

**Why:** Constitution governs all spec and implementation decisions. Must be read before writing any spec.

**How to apply:** All specs must align with these principles before proceeding.

## Core Principles
1. Spec-First: No code without an approved spec.
2. Agentic Development: Agents write code; humans write specs and approve.
3. Iterative Refinement: Fix specs, not generated code.
4. Separation of Concerns: frontend/, backend/, specs/ stay cleanly separated.
5. Single Source of Truth: /specs is authoritative; divergence is a spec deficiency.

## Technology Stack
- Frontend: Next.js 16+, TypeScript, Tailwind CSS
- Auth: Better Auth (frontend), JWT (backend)
- Backend: FastAPI (Python)
- ORM: SQLModel
- Database: Neon Serverless PostgreSQL

## API Standards
- All endpoints RESTful under /api/
- All endpoints require valid JWT Bearer token
- JWT must contain user_id, be signed with shared secret, expire automatically
- All DB queries must filter by user_id (user isolation)
- No hardcoded secrets — use .env

## Existing Task Endpoints (Phase II)
GET/POST /api/{user_id}/tasks
GET/PUT/DELETE /api/{user_id}/tasks/{id}
PATCH /api/{user_id}/tasks/{id}/complete

## Feature Numbering Convention
- Branches and spec directories use zero-padded 3-digit prefix: 001-, 002-, etc.
- Find the highest number across all local branches AND specs/ directories, use N+1.
- Spec dirs: specs/<number>-<short-name>/
- PHR dirs: history/prompts/<number>-<short-name>/

## Active Features
- 001-fastapi-todo-backend: Phase II FastAPI backend
- 001-frontend-ui: Phase II Next.js frontend
- 002-todo-ai-chatbot: Phase III AI chatbot (spec complete, plan pending)
