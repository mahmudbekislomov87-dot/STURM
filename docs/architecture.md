# STURM — Architecture

## Product boundary

STURM is a workspace for people and organizations to coordinate AI employees and deterministic automations. It is not a single chatbot and must not require one specific model provider.

## Implemented MVP modules

1. **Workspace persistence** — local default workspace and SQLAlchemy models; SQLite by default, configurable database URL.
2. **AI provider gateway** — OpenAI-compatible chat-completions transport, provider selection, fallback, model override, and encrypted workspace credentials.
3. **Employee runtime baseline** — ten starter templates, employee instructions, provider/model preference, task assignment, execution, and saved results.
4. **Workflow engine baseline** — manually triggered deterministic steps for creating tasks and updating task statuses.
5. **Approvals** — optional human review of AI employee results before tasks are marked completed.
6. **Dashboard** — employee, task, workflow, provider, and approval views backed by API data.

## Security and product rules

- Provider credentials are encrypted before they are stored and are never returned by API responses.
- The local vault key is excluded from source control. Production deployments must supply and back up the encryption key using a secret manager.
- Provider adapters sit behind one gateway; business logic does not call vendor SDKs directly.
- AI output is not allowed to claim external actions were performed.
- The initial workflow actions only modify STURM's own database. External side effects require future permission checks, idempotency protection, and approval gates.
- A workflow must be able to run without an LLM when its logic is deterministic.
- Employee outputs can be held in an approval queue until a human approves or rejects them.

## Provider gateway

The gateway merges environment-defined providers with encrypted workspace provider records. A preferred provider is attempted first; if it fails, other enabled providers are tried in order. Each employee can override the workspace default provider and model.

The initial transport targets OpenAI-compatible `/chat/completions` endpoints. Native provider-specific APIs, streaming, token/cost metering, quota classification, and billing are not yet implemented.

## Workflow engine

A workflow stores a validated list of steps and can be manually run. Current safe actions:

- `create_task` — create a task, optionally assigned to an active employee.
- `update_task_status` — update the status of a task in the same workspace.

Workflow execution history records status, outputs, and failures and is available through the API. Scheduled triggers, branching, loops, webhooks, and external integrations are future work.

## Delivery status

1. Repository foundation and health checks. **Implemented**
2. Persistent workspace, employee and task APIs. **Implemented; runtime verification pending**
3. Provider-neutral gateway and encrypted provider management. **Implemented; runtime verification pending**
4. Employee task execution and output storage. **Implemented; runtime verification pending**
5. Human approval queue. **Implemented; runtime verification pending**
6. Deterministic workflow builder and runner. **Implemented; runtime verification pending**
7. Authentication, multi-tenant organizations, migrations, integrations, observability, and production hardening. **Not yet implemented**

## MVP boundary

The current product is a local, single-workspace MVP. It is not yet safe to expose as a public multi-tenant SaaS until authentication, authorization, isolation, migrations, rate limiting, audit logging, and deployment hardening are completed.
