# TaskFlow — AI-Powered Todo Chatbot

A full-stack todo application with a natural language chatbot interface. Built with FastAPI, OpenAI Agents SDK, MCP (Model Context Protocol), and Next.js.

## Architecture

```
frontend/          Next.js 15 chat UI (Better Auth, Tailwind CSS)
backend/           FastAPI + OpenAI Agents SDK + MCP server
  app/             Application core (models, routers, schemas, services)
  agents/          OpenAI Agent definition and runner
  mcp_tools/       MCP tool implementations (add, list, complete, update, delete)
  mcp_server.py    MCP server entry point (stdio transport)
  migrations/      Alembic database migrations
  tests/           Integration test suite (66 tests)
specs/             Spec-Kit Plus specification files
```

**How it works:**
1. User sends a natural language message via the chat UI
2. The stateless `POST /api/{user_id}/chat` endpoint verifies the JWT, loads conversation history from the database, and invokes the AI agent
3. The OpenAI Agent (via Agents SDK) decides which MCP tools to call
4. MCP tools call back to the FastAPI tasks API to read/write task data
5. Both user and assistant messages are persisted atomically
6. Conversation history resumes automatically after server restarts

---

## Prerequisites

- Python 3.11+
- Node.js 20+
- PostgreSQL database (e.g. [Neon](https://neon.tech))
- OpenAI API key

---

## Setup

### 1. Clone the repository

```bash
git clone <repo-url>
cd chatbot-phase3
```

### 2. Backend

```bash
cd backend

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

Create `backend/.env`:

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:password@host/dbname?sslmode=require

# Auth
BETTER_AUTH_SECRET=<at-least-32-character-random-secret>
BETTER_AUTH_URL=http://localhost:8000
ALLOWED_ORIGINS=http://localhost:3000
ENVIRONMENT=development

# AI Agent
OPENAI_API_KEY=sk-...
AGENT_MODEL=gpt-4o-mini
AGENT_TIMEOUT_SECONDS=25

# Internal MCP tool calls
INTERNAL_API_URL=http://localhost:8000
```

### 3. Database migrations

```bash
cd backend
python -m alembic upgrade head
```

This creates all required tables:
- `users`, `sessions` — authentication
- `tasks` — todo items
- `conversations`, `messages` — chat history

### 4. Frontend

```bash
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_AUTH_URL=http://localhost:8000
```

---

## Running Locally

Start the backend (in one terminal):

```bash
cd backend
.venv/Scripts/uvicorn app.main:app --reload   # Windows
# OR
uvicorn app.main:app --reload                  # Mac/Linux
```

Start the frontend (in another terminal):

```bash
cd frontend
npm run dev
```

Open **http://localhost:3000** in your browser.

> The MCP server (`mcp_server.py`) is spawned automatically by the agent runner as a subprocess — no separate startup needed.

---

## Features

| Feature | Description |
|---------|-------------|
| Add task | "Add a task to buy groceries" |
| List tasks | "What are my tasks?" |
| Complete task | "Mark buy groceries as done" |
| Update task | "Rename buy groceries to buy organic groceries" |
| Delete task | "Delete buy groceries" |
| Conversation history | All messages persisted — resumes after server restart |
| Error handling | Human-readable responses for all error paths |
| User isolation | JWT-enforced — users can only access their own data |

---

## Running Tests

```bash
cd backend
pytest tests/ -v
# 66 tests — auth, chat endpoint, MCP tools, messages, user isolation
```

---

## API Reference

Interactive docs available at **http://localhost:8000/docs** when the backend is running.

Key endpoints:

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/auth/sign-up` | Register a new user |
| `POST` | `/api/auth/sign-in/email` | Sign in, receive session token |
| `POST` | `/api/{user_id}/chat` | Send a chat message, receive AI reply |
| `GET` | `/api/{user_id}/conversations/{conv_id}/messages` | Fetch conversation history |
| `GET` | `/api/{user_id}/tasks` | List tasks |
| `POST` | `/api/{user_id}/tasks` | Create a task |
| `GET` | `/health` | Health check |

---

## Specifications

Full development specs are in `specs/002-todo-ai-chatbot/`:

| File | Contents |
|------|----------|
| `spec.md` | Feature requirements and user stories |
| `plan.md` | Architecture decisions |
| `tasks.md` | 70 implementation tasks across 11 phases |
| `data-model.md` | Database schema |
| `contracts/` | API contracts |
| `research.md` | Technology research notes |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 15, TypeScript, Tailwind CSS, Better Auth |
| Backend | FastAPI, SQLModel, Alembic, pg8000 |
| AI | OpenAI Agents SDK, GPT-4o-mini |
| MCP | Official MCP SDK (`mcp` package), stdio transport |
| Database | PostgreSQL (Neon) |
| Auth | Better Auth (session tokens) |
