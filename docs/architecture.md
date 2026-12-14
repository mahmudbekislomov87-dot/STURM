# STURM — Initial Architecture

## Product boundary

STURM is a workspace for people and organizations to coordinate AI employees and automations. It is not a single chatbot and must not require one specific model provider.

## Core modules

1. **Workspace & identity** — users, organizations, memberships, roles, sessions.
2. **AI provider gateway** — provider adapters, model catalogue, routing, usage tracking, credential references.
3. **Employee runtime** — employee definitions, tools, instructions, task execution, checkpoints.
4. **Workflow engine** — deterministic triggers, conditions, actions, retries, schedules.
5. **Approvals & policy** — scoped permissions, approval requests, action limits, audit events.
6. **Integrations** — external services connected through explicit scopes.
7. **Observability** — task history, traces, costs, errors, and execution status.

## Non-negotiable design rules

- Provider adapters implement a common internal interface; business logic never calls a vendor SDK directly.
- AI-generated plans are proposals until validated against policy.
- External side effects are permission-checked and idempotency-protected.
- Credentials are never stored in source control or exposed to the browser.
- Every meaningful action has an audit event.
- A workflow must be able to run without an LLM when its logic is deterministic.
- Human approval is required for high-impact actions unless an administrator explicitly configures a safe policy.

## Initial delivery sequence

1. Repository foundation and health checks.
2. Database, migrations, and workspace identity.
3. Provider-neutral model gateway.
4. Task and employee data model.
5. Safe execution runtime and approval gates.
6. Workflow builder and integration framework.
7. First practical employee templates.

## Current implementation status

Only the repository scaffold, basic API health route, and static dashboard preview exist. No production authentication, database, AI calls, or automation execution has been implemented.
