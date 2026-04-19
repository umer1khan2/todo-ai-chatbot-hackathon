# MCP Tool Contracts: Todo AI Chatbot

**Branch**: `002-todo-ai-chatbot` | **Date**: 2026-03-14
**Scope**: Internal tool contracts for the MCP server. Not publicly exposed.

---

## Overview

All five tools are implemented in `backend/mcp_tools/` and registered in `backend/mcp_server.py`.
They are invoked exclusively by the OpenAI Agents SDK agent via the MCP stdio protocol.

**User isolation rule** (applies to ALL tools):
- `user_id` is always injected from the agent's run context (sourced from the verified JWT)
- Tasks belonging to a different user MUST return `{"error": "not_found"}` — never disclose cross-user data
- Write operations (complete, update, delete) MUST verify task ownership before executing

---

## Tool: `add_task`

**Purpose**: Create a new task for the authenticated user.

**Inputs**:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `user_id` | string (UUID) | Yes | Injected from agent context; never from message content |
| `title` | string | Yes | Task title; 1–255 characters |
| `description` | string | No | Task description; defaults to null |

**Output (success)**:
```json
{
  "id": "<uuid>",
  "user_id": "<uuid>",
  "title": "<string>",
  "description": "<string|null>",
  "completed": false,
  "created_at": "<ISO 8601>",
  "updated_at": "<ISO 8601>"
}
```

**Output (error)**:
```json
{ "error": "creation_failed", "message": "<reason>" }
```

**Internal call**: `POST /api/{user_id}/tasks`

---

## Tool: `list_tasks`

**Purpose**: Retrieve all tasks belonging to the authenticated user.

**Inputs**:
| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `user_id` | string (UUID) | Yes | — | Injected from agent context |
| `include_completed` | boolean | No | `false` | Whether to include completed tasks |

**Output (success)**:
```json
[
  {
    "id": "<uuid>",
    "title": "<string>",
    "description": "<string|null>",
    "completed": false,
    "created_at": "<ISO 8601>"
  }
]
```

Empty list `[]` when user has no matching tasks.

**Internal call**: `GET /api/{user_id}/tasks?include_completed={bool}`

---

## Tool: `complete_task`

**Purpose**: Mark a specific task as completed.

**Inputs**:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `user_id` | string (UUID) | Yes | Injected from agent context |
| `task_id` | string (UUID) | Yes | ID of the task to complete |

**Output (success)**:
```json
{
  "id": "<uuid>",
  "title": "<string>",
  "completed": true,
  "updated_at": "<ISO 8601>"
}
```

**Output (not found / wrong user)**:
```json
{ "error": "not_found", "message": "Task not found" }
```

**Output (already complete)**:
```json
{ "error": "already_completed", "message": "Task is already marked complete" }
```

**Internal call**: `PATCH /api/{user_id}/tasks/{task_id}/complete`

---

## Tool: `update_task`

**Purpose**: Update the title and/or description of a task.

**Inputs**:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `user_id` | string (UUID) | Yes | Injected from agent context |
| `task_id` | string (UUID) | Yes | ID of the task to update |
| `title` | string | No | New title (at least one of title/description required) |
| `description` | string | No | New description |

**Constraint**: At least one of `title` or `description` must be provided.

**Output (success)**:
```json
{
  "id": "<uuid>",
  "title": "<string>",
  "description": "<string|null>",
  "completed": false,
  "updated_at": "<ISO 8601>"
}
```

**Output (not found / wrong user)**:
```json
{ "error": "not_found", "message": "Task not found" }
```

**Output (no fields provided)**:
```json
{ "error": "invalid_input", "message": "At least one of title or description must be provided" }
```

**Internal call**: `PUT /api/{user_id}/tasks/{task_id}`

---

## Tool: `delete_task`

**Purpose**: Permanently delete a task.

**Inputs**:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `user_id` | string (UUID) | Yes | Injected from agent context |
| `task_id` | string (UUID) | Yes | ID of the task to delete |

**Output (success)**:
```json
{ "deleted": true, "task_id": "<uuid>" }
```

**Output (not found / wrong user)**:
```json
{ "error": "not_found", "message": "Task not found" }
```

**Internal call**: `DELETE /api/{user_id}/tasks/{task_id}`

---

## Internal Service Authentication

All MCP tool calls to the task API use an internal service token:

```
Authorization: Bearer {INTERNAL_SERVICE_TOKEN}
```

`INTERNAL_SERVICE_TOKEN` is a long-lived JWT or static secret set via environment variable. It grants access to task CRUD without re-verifying the user's token (the user_id in the path provides the scoping). This token MUST NOT be exposed to clients.

---

## Error Taxonomy

| Error Key | HTTP Status from Task API | When Returned |
|-----------|--------------------------|---------------|
| `not_found` | 404 | Task doesn't exist or belongs to another user |
| `already_completed` | 409 | Task already has `completed: true` |
| `invalid_input` | 400/422 | Missing required fields or constraint violation |
| `creation_failed` | 500 | Database error during task creation |
| `internal_error` | 500 | Unexpected error in tool execution |
