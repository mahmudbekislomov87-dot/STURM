# STURM — Architecture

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

## AI gateway — first implementation

The initial gateway supports OpenAI-compatible `/chat/completions` endpoints through one HTTP client abstraction. Provider configuration is supplied by backend environment variables:

- `AI_PROVIDERS_JSON`: array of provider records (`name`, `base_url`, `api_key`, `model`, optional `enabled`).
- `AI_DEFAULT_PROVIDER`: preferred provider name.

The gateway exposes safe provider metadata and a chat endpoint. It never returns API keys. If the preferred provider fails, the gateway tries the other enabled providers in configured order. This first iteration does not yet include user-level encrypted credential storage, usage billing, rate-limit classification, streaming, or native vendor-specific adapters.

## Delivery sequence

1. Repository foundation and health checks. **Implemented**
2. Provider-neutral AI gateway baseline. **Implemented; local runtime verification pending**
3. Database, migrations, workspace identity, and authentication.
4. Task and employee data model.
5. Safe execution runtime and approval gates.
6. Workflow engine and integration framework.
7. First practical employee templates.

## Current implementation status

The repository contains a FastAPI foundation, a static Next.js dashboard, and initial provider-neutral AI gateway endpoints. Production authentication, persistence, agent execution, integrations, and approval workflows are not implemented yet.
