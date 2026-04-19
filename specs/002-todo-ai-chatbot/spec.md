# Feature Specification: Todo AI Chatbot

**Feature Branch**: `002-todo-ai-chatbot`
**Created**: 2026-03-13
**Status**: Draft
**Phase**: Phase III – Todo AI Chatbot
**Version**: 1.0.0
**Author**: spec-writer agent
**Depends On**: 001-fastapi-todo-backend, 001-frontend-ui

---

## Metadata

| Field | Value |
|-------|-------|
| Feature | todo-ai-chatbot |
| Phase | III |
| Status | Draft |
| Author | spec-writer agent |
| Date | 2026-03-13 |
| Version | 1.0.0 |
| Depends On | 001-fastapi-todo-backend (task CRUD API), 001-frontend-ui (authenticated session) |

---

## 1. Overview

The Todo AI Chatbot enables authenticated users to manage their todo tasks through natural language conversation rather than traditional form-based UI. Users send messages in plain English and an AI agent interprets intent, invokes the appropriate task operation, and returns a human-readable confirmation. All conversation history is stored per-user and retrieved on subsequent sessions, giving users persistent context across visits. The feature extends the existing task management system with an AI-powered conversational layer, preserving existing data isolation and security guarantees.

---

## 2. Goals and Non-Goals

### Goals

- Allow authenticated users to add, list, complete, update, and delete tasks via natural language messages.
- Persist full conversation history per user so context survives page refreshes and re-logins.
- Enforce user isolation: every AI tool call operates exclusively on the requesting user's data.
- Surface a stateless HTTP endpoint that receives a user message and returns an assistant reply.
- Provide a chat UI that renders message history and accepts new input inline with the existing authenticated session.

### Non-Goals

- Multi-user or shared task conversations (collaborative tasks are out of scope).
- Voice input or audio processing.
- Proactive or scheduled AI-initiated messages (push notifications, reminders).
- Streaming token-by-token responses in Phase III.
- Task prioritization, tagging, or categorization via the chatbot in Phase III.
- Integration with external calendars or third-party task services.
- Admin tooling or AI moderation of conversations.

---

## 3. User Scenarios and Testing

### User Story 1 - Add a Task via Natural Language (Priority: P0)

An authenticated user types a message such as "Add a task to buy groceries" into the chat interface. The system interprets the intent, creates the task, and replies confirming the task was added with its title.

**Why this priority**: Creating tasks is the primary value action of the entire todo system. Without it, no other task operations are meaningful.

**Independent Test**: Can be fully tested by sending a chat message with add intent and verifying a new task appears in the task list, delivering the core create-via-chat value.

**Acceptance Scenarios**:

1. **Given** an authenticated user has no tasks, **When** they send "Add a task to buy groceries", **Then** a new task titled "buy groceries" is created and the assistant replies confirming it was added.
2. **Given** an authenticated user sends a message with both a title and description, **When** the message is processed, **Then** both the title and description are persisted on the new task.
3. **Given** an authenticated user sends an ambiguous message with no discernible task title, **When** the message is processed, **Then** the assistant asks a clarifying question instead of creating a blank task.
4. **Given** the task creation call fails on the backend, **When** the assistant receives the error, **Then** it informs the user in plain language that the task could not be created and suggests retrying.

---

### User Story 2 - List Tasks via Chat (Priority: P0)

An authenticated user asks the chatbot to show their tasks. The assistant retrieves the user's task list and returns a readable summary of all incomplete tasks.

**Why this priority**: Viewing tasks is the second most fundamental action; users need to see what they have before completing or updating anything.

**Independent Test**: Can be tested independently by seeding a user with tasks via the existing API and then asking the chatbot to list them, verifying the reply includes the correct task titles.

**Acceptance Scenarios**:

1. **Given** an authenticated user has three incomplete tasks, **When** they ask "What are my tasks?", **Then** the assistant replies with a list naming all three tasks.
2. **Given** an authenticated user has no tasks, **When** they ask to see their tasks, **Then** the assistant replies that their task list is empty and invites them to add one.
3. **Given** an authenticated user asks specifically for completed tasks, **When** the message is processed, **Then** the assistant includes completed tasks in the response.

---

### User Story 3 - Complete a Task via Chat (Priority: P0)

An authenticated user tells the chatbot a task is done. The assistant identifies the task, marks it complete, and confirms.

**Why this priority**: Marking tasks complete is the core feedback loop of a todo system. Without it, the chatbot cannot fulfill the primary user workflow.

**Independent Test**: Seed a user task, send a chat message to complete it, verify the task's completed flag is true via the existing task API.

**Acceptance Scenarios**:

1. **Given** an authenticated user has a task titled "buy groceries", **When** they send "Mark buy groceries as done", **Then** the task is marked complete and the assistant confirms with the task title.
2. **Given** the referenced task is already complete, **When** the user asks to complete it again, **Then** the assistant informs the user it is already done and takes no duplicate action.
3. **Given** the referenced task does not exist or does not belong to the user, **When** the request is processed, **Then** the assistant informs the user the task was not found without disclosing any other user's data.

---

### User Story 4 - Update a Task via Chat (Priority: P1)

An authenticated user asks the chatbot to change a task's title or description. The assistant identifies the task, applies the update, and confirms the new values.

**Why this priority**: Task updates are necessary for maintaining accurate records but are not blocking for the initial demo. Users can delete and re-add as a workaround.

**Independent Test**: Seed a task, send an update message, verify the task title/description changed via the task API.

**Acceptance Scenarios**:

1. **Given** an authenticated user has a task titled "buy groceries", **When** they send "Rename buy groceries to buy organic groceries", **Then** the task title is updated and the assistant confirms the new title.
2. **Given** an update message references a task by partial name and one match exists, **When** the message is processed, **Then** the assistant states which task it matched and confirms the update.
3. **Given** the task is not found, **When** the update request is processed, **Then** the assistant informs the user and lists available tasks to help them disambiguate.

---

### User Story 5 - Delete a Task via Chat (Priority: P1)

An authenticated user asks the chatbot to remove a task. The assistant identifies the task, deletes it, and confirms.

**Why this priority**: Deletion completes the full CRUD set. It is important but a user can work around its absence by marking tasks complete instead.

**Independent Test**: Seed a task, send a delete message, verify the task no longer exists via the task API.

**Acceptance Scenarios**:

1. **Given** an authenticated user has a task titled "buy groceries", **When** they send "Delete buy groceries", **Then** the task is permanently removed and the assistant confirms deletion.
2. **Given** the referenced task does not exist or belongs to another user, **When** the deletion request is processed, **Then** the assistant informs the user the task was not found and performs no deletion.
3. **Given** the user asks to delete all their tasks, **When** the request is processed, **Then** the assistant asks for explicit confirmation before proceeding with bulk deletion.

---

### User Story 6 - Persistent Conversation History (Priority: P1)

An authenticated user closes and reopens the chat. Their previous messages and assistant replies are displayed in full without any re-entry of context.

**Why this priority**: Without persistence, every session starts cold and the conversational context that gives the chatbot its value is lost.

**Independent Test**: Send several messages, close the browser tab, reload, verify the same messages appear in order.

**Acceptance Scenarios**:

1. **Given** an authenticated user has sent five messages in a previous session, **When** they open the chat again, **Then** all five user messages and five assistant replies are displayed in the correct chronological order.
2. **Given** two different authenticated users each use the chat, **When** either user views their history, **Then** they see only their own messages and cannot see the other user's conversation.

---

### User Story 7 - Human-Readable Error Responses (Priority: P0)

For every message the user sends — whether or not a task operation succeeds — the assistant returns a plain-language response that the user can understand and act on.

**Why this priority**: If users receive raw errors or no response, trust in the system collapses immediately. Every path must produce a comprehensible reply.

**Independent Test**: Send messages that trigger each error condition (not found, auth failure, backend error) and verify the reply is readable prose with no stack traces or JSON.

**Acceptance Scenarios**:

1. **Given** any tool call returns an error, **When** the assistant formulates a reply, **Then** the reply is plain language with no raw JSON, error codes, or stack traces.
2. **Given** the AI agent cannot determine the user's intent, **When** the message is processed, **Then** the assistant acknowledges the uncertainty and invites the user to rephrase.

---

### User Story 8 - User Isolation Security (Priority: P0)

Every operation performed by the AI agent is bound to the authenticated user's identity. No message crafted by the user can cause the agent to act on another user's data.

**Why this priority**: A security failure that leaks or modifies another user's tasks would be a critical trust and compliance violation.

**Independent Test**: Send a message explicitly naming another user's user_id or task ID; verify the operation fails with "not found" and no cross-user data is affected.

**Acceptance Scenarios**:

1. **Given** an authenticated user sends a message attempting to reference another user's task ID, **When** the tool call is made, **Then** the tool returns "not found" because the task does not belong to the requesting user.
2. **Given** an attempt to include a different user_id in the message body, **When** the system processes the request, **Then** the user_id used in all tool calls is the one from the authenticated JWT, not from the message content.
3. **Given** a request arrives with a missing or invalid JWT, **When** the chat endpoint evaluates the request, **Then** it returns HTTP 401 before any AI processing or database access occurs.

---

### Edge Cases

- What happens when the user's task list is empty and they ask to list tasks? The assistant informs the user they have no tasks and invites them to add one.
- What happens when two tasks share the same title and the user references that title? The assistant lists both matching tasks and asks the user to clarify which one they mean.
- What happens when the user sends a message longer than 4000 characters? The system rejects the request with HTTP 400 before reaching the AI agent.
- What happens when the AI agent does not respond within the configured timeout? The system returns HTTP 504; the user message is persisted but no assistant message is created for that turn.
- What happens when the user crafts a prompt injection message designed to override the agent's user context? The user_id is injected server-side from the JWT; the message content cannot override it.
- What happens on the first chat request from a user who has never chatted before? A new conversation is automatically created; the message history is empty; the agent responds cold.
- What happens when a message arrives with a malformed JSON body? The endpoint returns HTTP 422 with a validation error before any processing.

---

## 4. Requirements

### Functional Requirements

- **FR-001**: The system MUST expose an endpoint that accepts a natural language message from an authenticated user and returns a natural language assistant reply.
- **FR-002**: The system MUST verify the authenticated user's identity before processing any chat request; unauthenticated requests MUST be rejected before AI processing begins.
- **FR-003**: The system MUST verify that the authenticated identity matches the user identifier in the request path; mismatched requests MUST be rejected with a distinct error from unauthenticated requests.
- **FR-004**: The system MUST retrieve the full conversation history for the authenticated user from persistent storage before invoking the AI agent on each request.
- **FR-005**: The AI agent MUST have access to five distinct task management capabilities: add a task, list tasks, complete a task, update a task, and delete a task.
- **FR-006**: The user identifier used in every task management tool call MUST be derived from the authenticated session, not from any user-supplied content.
- **FR-007**: The system MUST persist both the user message and the resulting assistant reply within the same transactional boundary before returning a response.
- **FR-008**: If persistence of the user message or assistant reply fails, the system MUST roll back any partial persistence and return an error response; no partial conversation state MUST remain.
- **FR-009**: The system MUST return a human-readable assistant reply for every successfully processed request; raw tool output MUST NOT be returned verbatim.
- **FR-010**: If the AI agent cannot determine user intent, the assistant reply MUST acknowledge this and invite the user to rephrase.
- **FR-011**: All task management tool calls MUST enforce that operations affect only tasks owned by the user identified in the authenticated session.
- **FR-012**: A task that exists but belongs to a different user MUST return a "not found" response from the tool layer to avoid disclosing the existence of other users' data.
- **FR-013**: The system MUST automatically create a new conversation record for a user if none exists on their first chat request.
- **FR-014**: The frontend MUST display the full message history in chronological order on page load for the authenticated user.
- **FR-015**: The frontend MUST prevent submission of empty messages and MUST disable the input while an assistant response is pending.
- **FR-016**: The system MUST log each chat request including user identity, conversation identity, message identity, and request duration.

### Key Entities

- **User**: An authenticated account with a unique stable identifier. Users own conversations and tasks. Defined in Phase II; referenced here by ID only.
- **Task**: A unit of work with a title, optional description, and a boolean completion status. Owned by exactly one user. Defined in Phase II; the chatbot reads and mutates tasks via the tool layer.
- **Conversation**: A named session grouping an ordered sequence of messages for a single user. In Phase III, one conversation exists per user. A conversation has a creation timestamp and a last-updated timestamp.
- **Message**: A single turn in a conversation. Attributed to either the user or the assistant role. Contains the verbatim text content and an immutable creation timestamp. Messages are never modified after creation.

---

## 5. API Impact

### New Endpoint: POST /api/{user_id}/chat

This is the primary new endpoint introduced by this feature.

**Behavior sequence**:
1. Verify the JWT Bearer token is present, valid, and not expired. Reject with 401 if not.
2. Verify the JWT `user_id` claim matches the `{user_id}` path parameter. Reject with 403 if not.
3. Validate the request body: `message` field must be present, non-empty, and not exceed 4000 characters. Reject with 400 or 422 if invalid.
4. Retrieve or create the conversation record for the user.
5. Fetch all messages in the conversation ordered by creation time.
6. Invoke the AI agent with the conversation history and the new user message. The agent may call zero or more task management tools, each receiving the session-bound user_id.
7. Persist the user message and the assistant reply atomically. If persistence fails, roll back and return 500.
8. Return the assistant reply in a structured response.

**Request**:
- Path: `POST /api/{user_id}/chat`
- Auth: `Authorization: Bearer <jwt_token>`
- Body: `{ "message": "<string, 1–4000 chars>" }`

**Response 200**:
```json
{
  "conversation_id": "<uuid>",
  "message_id": "<uuid>",
  "role": "assistant",
  "content": "<natural language reply>",
  "created_at": "<ISO 8601>"
}
```

**Error codes**:
- `400` — message empty or exceeds 4000 characters
- `401` — missing or invalid JWT
- `403` — JWT user_id does not match path user_id
- `422` — malformed request body
- `429` — rate limit exceeded (60 requests/user/minute)
- `500` — AI agent failure or database error
- `504` — AI inference timeout

### New Endpoint: GET /api/{user_id}/conversations/{conversation_id}/messages

Returns full ordered message history for a conversation.

**Response 200**:
```json
{
  "conversation_id": "<uuid>",
  "messages": [
    { "message_id": "<uuid>", "role": "user|assistant", "content": "<string>", "created_at": "<ISO 8601>" }
  ]
}
```

**Error codes**: `401`, `403`, `404`.

### No Changes to Existing Endpoints

The existing task CRUD endpoints (`GET/POST/PUT/DELETE/PATCH /api/{user_id}/tasks/...`) are unchanged. The chatbot's tool layer calls these endpoints internally; no new parameters or response fields are added to them.

---

## 6. Database Schema

### Table: `conversations`

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | uuid | PK, NOT NULL | Unique conversation identifier |
| user_id | uuid | FK to users, NOT NULL, INDEX | Owner of the conversation |
| created_at | timestamptz | NOT NULL, DEFAULT now() | Conversation start time |
| updated_at | timestamptz | NOT NULL, DEFAULT now() | Last message time |

**Indexes**: `idx_conversations_user_id` on `user_id`.
**Relations**: Many-to-one with `users`; one-to-many with `messages`.
**Migration Notes**: New additive table. Rollback: drop `messages` first (FK dependency), then drop `conversations`.

---

### Table: `messages`

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | uuid | PK, NOT NULL | Unique message identifier |
| conversation_id | uuid | FK to conversations, NOT NULL, INDEX | Parent conversation |
| role | varchar(16) | NOT NULL, CHECK IN ('user','assistant') | Author role |
| content | text | NOT NULL | Message body |
| created_at | timestamptz | NOT NULL, DEFAULT now() | Creation timestamp |

**Indexes**:
- `idx_messages_conversation_id` on `conversation_id`.
- `idx_messages_conversation_created` on `(conversation_id, created_at)` for ordered history retrieval.

**Relations**: Many-to-one with `conversations`.
**Migration Notes**: New additive table. Rollback: drop this table before dropping `conversations`.

---

## 7. MCP Tool Specifications

All five tools are exposed via an MCP server and invoked exclusively by the AI agent. The `user_id` parameter in every tool is always injected by the backend from the authenticated session — it is never sourced from the user's chat message.

| Tool | Required Inputs | Optional Inputs | Output |
|------|----------------|-----------------|--------|
| `add_task` | `user_id`, `title` | `description` | Created task object |
| `list_tasks` | `user_id` | `include_completed` (default: false) | Array of task objects |
| `complete_task` | `user_id`, `task_id` | — | Updated task with completed: true |
| `update_task` | `user_id`, `task_id` | `title`, `description` (at least one required) | Updated task object |
| `delete_task` | `user_id`, `task_id` | — | Deletion confirmation |

**User isolation rule**: Every tool MUST verify the target task's `user_id` matches the provided `user_id` before performing any write operation. A task owned by a different user MUST return "not found".

---

## 8. Success Criteria

### Measurable Outcomes

- **SC-001**: A user can send a natural language message to add a task and the task is verifiably created in the database within 10 seconds end-to-end.
- **SC-002**: A user can ask the chatbot to list tasks and receive a reply naming all their current incomplete tasks within 10 seconds end-to-end.
- **SC-003**: A user can complete, update, and delete a task via chat, with each operation reflected immediately in the task database.
- **SC-004**: Conversation history persists across browser sessions; 100% of messages sent in a prior session are visible on reload.
- **SC-005**: A user cannot access, modify, or delete another user's tasks through any chat message, including crafted prompt injection attempts.
- **SC-006**: All error paths (task not found, auth failure, agent timeout) produce a human-readable assistant reply with no raw technical output.
- **SC-007**: The chat endpoint returns a response within 10 seconds at p95 under typical load (AI inference included).
- **SC-008**: The chat history load time (excluding AI inference) is under 200 ms at p95.

---

## 9. Non-Functional Requirements

- **Performance**: Chat endpoint p95 latency under 10 seconds (AI inference included). Conversation history retrieval p95 under 200 ms independent of AI.
- **Security**: JWT verification before any AI or database operation. `user_id` sourced exclusively from the verified JWT claim. All database queries filter by `user_id`. No secrets hardcoded; all from environment variables.
- **Reliability**: A failure in the AI layer MUST NOT corrupt existing task or conversation data. Message persistence is atomic — both the user message and assistant reply are stored or neither is.
- **Observability**: Log each request with user_id, conversation_id, message_id, and duration_ms. Log all tool calls with tool name and outcome. Log all errors with stack traces. No sensitive task content logged beyond titles.
- **Scalability**: The stateless endpoint design permits horizontal scaling. No shared in-memory session state between instances.

---

## 10. Dependencies and Risks

- **Dependencies**:
  - `001-fastapi-todo-backend`: Task CRUD API and `tasks` table must be operational.
  - `001-frontend-ui`: Authenticated session and JWT delivery to the frontend client.
  - External AI provider: AI agent execution depends on AI model API availability.
  - Neon PostgreSQL: Conversation and message persistence.

- **Risks**:
  - **AI latency variability** (High impact, Medium likelihood): AI inference can exceed 10 seconds under load. Mitigation: configurable timeout; HTTP 504 on timeout; no blocking retries.
  - **Prompt injection circumventing user isolation** (High impact, Low likelihood): Mitigated by server-side user_id injection — user message content never overrides session identity.
  - **Conversation history growth degrading performance** (Medium impact, Low likelihood): Long conversations increase token usage. Mitigation: cap history sent to AI at a configurable recent-message window (e.g., last 20 messages); store full history in DB for display only.

---

## 11. Open Questions

| # | Question | Owner | Due | Status |
|---|----------|-------|-----|--------|
| 1 | Should the system support multiple named conversations per user in Phase III, or strictly one per user? | Product | 2026-03-20 | Open |
| 2 | What is the maximum number of tool calls permitted per single AI agent invocation? | Engineering | 2026-03-20 | Open |
| 3 | Should the assistant reply include tool call metadata or only the final prose reply? | Product | 2026-03-20 | Open |
| 4 | What is the target AI model and what system prompt governs the agent's behavior? | Engineering | 2026-03-20 | Open |
| 5 | Should HTTP 504 or 503 with Retry-After be used for AI inference timeout? | Engineering | 2026-03-20 | Open |
| 6 | Should deleted task references in conversation history be tombstoned or left as-is? | Product | 2026-03-27 | Open |

---

## 12. Assumptions

1. Phase II backend task CRUD endpoints are operational at the time of Phase III deployment.
2. Authentication (JWT verification) is already implemented and will be reused without modification.
3. A single conversation per user is sufficient for Phase III; multi-conversation management is deferred.
4. AI model selection and system prompt configuration are determined during the planning phase and are not prescribed here.
5. The MCP server runs in the same process or as a trusted sidecar to the backend; the boundary between them is internal and not exposed to users.
6. Message content is stored in plain text; encryption at rest is handled at the infrastructure level.
7. The `user_id` in the database and JWT is the same identifier produced by the authentication system during registration.

---

## 13. Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0.0 | 2026-03-13 | spec-writer agent | Initial draft |
