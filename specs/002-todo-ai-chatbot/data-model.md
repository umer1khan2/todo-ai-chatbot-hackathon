# Data Model: Todo AI Chatbot

**Branch**: `002-todo-ai-chatbot` | **Date**: 2026-03-14
**Derived from**: `specs/002-todo-ai-chatbot/spec.md` §6 (Database Schema) and §4 (Key Entities)

---

## Entity Overview

| Entity | Table | Status | Scope |
|--------|-------|--------|-------|
| User | `users` | Existing (Phase II) | Referenced by FK only |
| Task | `tasks` | Existing (Phase II) | Mutated by MCP tools via task API |
| Conversation | `conversations` | **New** | One per user in Phase III |
| Message | `messages` | **New** | Per-turn record; immutable after creation |

---

## Existing Entities (Reference Only)

### User (`users`)

Not modified. Referenced by `conversations.user_id` foreign key.

Key fields: `id` (UUID PK), `email`, `created_at`.

### Task (`tasks`)

Not modified. Mutated by MCP tools via the internal task API (not directly by new code).

Key fields: `id` (UUID PK), `user_id` (UUID FK), `title`, `description`, `completed`, `created_at`, `updated_at`.

---

## New Entities

### Conversation (`conversations`)

A conversation groups all messages for a single user. Phase III: one conversation per user.

```python
class Conversation(SQLModel, table=True):
    __tablename__ = "conversations"

    id: UUID = Field(
        default_factory=uuid4,
        primary_key=True,
        nullable=False,
    )
    user_id: UUID = Field(
        foreign_key="users.id",
        nullable=False,
        index=True,
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    messages: list["Message"] = Relationship(back_populates="conversation")
```

**Indexes**:
- `idx_conversations_user_id` on `(user_id)` — supports fast lookup of user's conversation

**Validation Rules**:
- `user_id` MUST reference an existing user; enforced by FK constraint
- `created_at` / `updated_at` MUST be set server-side; never from client input

**State Transitions**:
- Created: first chat request for user (auto-created if none exists)
- `updated_at` bumped: on each new message insert

**Relations**:
- Many-to-one with `users` (one conversation per user in Phase III)
- One-to-many with `messages`

---

### Message (`messages`)

A single turn in a conversation. Immutable after creation (content never updated).

```python
class Message(SQLModel, table=True):
    __tablename__ = "messages"

    id: UUID = Field(
        default_factory=uuid4,
        primary_key=True,
        nullable=False,
    )
    conversation_id: UUID = Field(
        foreign_key="conversations.id",
        nullable=False,
        index=True,
    )
    role: str = Field(
        nullable=False,
        sa_column=Column(
            String(16),
            CheckConstraint("role IN ('user', 'assistant')", name="chk_role"),
        ),
    )
    content: str = Field(nullable=False)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    conversation: Conversation = Relationship(back_populates="messages")
```

**Indexes**:
- `idx_messages_conversation_id` on `(conversation_id)` — for fetching all messages in a conversation
- `idx_messages_conversation_created` on `(conversation_id, created_at)` — for ordered history retrieval (p95 < 200 ms SLO)

**Validation Rules**:
- `role` MUST be exactly `'user'` or `'assistant'`; enforced by DB CHECK constraint
- `content` MUST be non-empty; enforced at application layer (Pydantic) and DB (NOT NULL)
- `created_at` set server-side; never from client input
- Messages are never modified after insertion (no UPDATE operations)

**State Transitions**: Messages have no state — they are created once and read thereafter.

**Relations**: Many-to-one with `conversations`.

---

## Migration Plan

### Forward Migration (apply in order)

```sql
-- Step 1: Create conversations table
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_conversations_user_id ON conversations(user_id);

-- Step 2: Create messages table
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id),
    role VARCHAR(16) NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_conversation_created ON messages(conversation_id, created_at);
```

### Rollback Migration

```sql
-- Must drop messages first (FK dependency)
DROP TABLE IF EXISTS messages;
DROP TABLE IF EXISTS conversations;
```

### Migration Notes
- Both tables are additive: no existing tables or data are modified
- `users` table must exist before conversations can be created (Phase II dependency)
- `tasks` table is not touched by this migration

---

## Pydantic Response Schemas

### `ConversationResponse`
```python
class ConversationResponse(BaseModel):
    conversation_id: UUID
    created_at: datetime
    updated_at: datetime
```

### `MessageResponse`
```python
class MessageResponse(BaseModel):
    message_id: UUID
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
```

### `ChatResponse`
```python
class ChatResponse(BaseModel):
    conversation_id: UUID
    message_id: UUID
    role: Literal["assistant"]
    content: str
    created_at: datetime
```

### `MessageHistoryResponse`
```python
class MessageHistoryResponse(BaseModel):
    conversation_id: UUID
    messages: list[MessageResponse]
```

---

## Query Patterns

### Get or Create Conversation for User

```python
async def get_or_create_conversation(session: AsyncSession, user_id: UUID) -> Conversation:
    stmt = select(Conversation).where(Conversation.user_id == user_id)
    result = await session.exec(stmt)
    conv = result.first()
    if conv is None:
        conv = Conversation(user_id=user_id)
        session.add(conv)
        await session.commit()
        await session.refresh(conv)
    return conv
```

### Fetch Ordered Message History

```python
async def get_messages(session: AsyncSession, conversation_id: UUID) -> list[Message]:
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    )
    result = await session.exec(stmt)
    return result.all()
```

### Persist Both Messages Atomically

**Note**: Uses the project's `AsyncSessionAdapter` from `backend/app/database.py` (Windows greenlet workaround). Match the pattern from `task_service.py` — single `commit()` for both inserts, explicit `rollback()` in except.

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
        await session.commit()           # single commit point — both or neither
        await session.refresh(user_msg)
        await session.refresh(assistant_msg)
        return user_msg, assistant_msg
    except Exception:
        await session.rollback()
        raise                            # caller catches and returns HTTP 500
```
