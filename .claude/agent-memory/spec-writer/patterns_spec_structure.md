---
name: patterns_spec_structure
description: Spec-Kit Plus conventions, user story format, and checklist structure observed in this project
type: project
---

## Spec-Kit Plus Format for this project

The project's spec template is at `.specify/templates/spec-template.md`. It uses a hybrid format:
- Top-level sections follow the template's User Scenarios + Requirements + Success Criteria structure
- This project's specs augment with Spec-Kit Plus sections: Overview, Goals/Non-Goals, API Specification, DB Schema, Business Logic, NFRs, Open Questions, Revision History

## User Story Format (from template)
Each story needs:
- Priority: P0 (blocking), P1 (important), P2 (nice to have)
- "Why this priority" explanation
- "Independent Test" description (how to test in isolation)
- Acceptance Scenarios in Given/When/Then format (minimum 2, include at least one error/edge)

## Functional Requirements Format
- FR-NNN: System MUST <specific, testable capability>
- Technology-agnostic — never name FastAPI, SQLModel, Next.js, etc. in FR statements
- Use [NEEDS CLARIFICATION: ...] only for genuinely unknown requirements

## Success Criteria Format
- SC-NNN: Measurable numeric outcome
- Must include latency targets, user behavior targets, or verification method

## Checklists
- Create at: `specs/<feature>/checklists/requirements.md`
- 11 categories: Completeness, Testability, No Implementation Details, No Placeholders, Security/Isolation, API Completeness, DB Schema, Tool Specs, NFRs, Open Questions, Constitution Alignment

## PHR Naming Convention
- Path: `history/prompts/<feature-name>/<ID>-<slug>.<stage>.prompt.md`
- ID is zero-padded 3-digit, starting at 001 per feature directory
- Stage for spec creation: "spec"
- Slug: short kebab-case title of the work done

## Key Entities (recurring across features)
- User: authenticated account, has user_id from Better Auth
- Task: title, optional description, completed boolean, created_at, updated_at, user_id FK
- Conversation (Phase III): groups messages per user, id, user_id, created_at, updated_at
- Message (Phase III): conversation_id, role (user|assistant), content text, created_at

## Security Invariant (critical)
user_id must ALWAYS come from the JWT, never from request body or AI message content.
"Not found" (not "forbidden") must be returned for cross-user resource access to prevent existence disclosure.
