# STURM

**AI Employee & Automation Platform**

STURM is a workspace for creating AI employees, assigning tasks, connecting model providers, running deterministic workflows, and reviewing AI work before it is approved.

## Product principles

- **Provider-independent AI:** connect and switch between supported model providers.
- **AI is optional:** deterministic workflows and task management remain available without an AI provider.
- **Human control:** employee outputs can require explicit review before completion.
- **Secure by default:** provider API keys are encrypted in the backend and never returned to the browser.
- **Visible execution:** tasks, results, failures, and workflow runs are represented in the workspace.

See [docs/mvp-checklist.md](docs/mvp-checklist.md) for the implemented scope and remaining release requirements.

## MVP capabilities

- Local workspace with persistent SQLite storage (PostgreSQL can be configured through `DATABASE_URL`).
- Create, pause, and manage AI employees with role instructions, including 10 starter role templates.
- Assign a preferred provider and optional model to each employee.
- Create tasks, assign employees, execute tasks through the AI Gateway, and retain outputs.
- Connect, choose a default, and remove workspace AI providers from the dashboard; the API also supports provider updates and key rotation.
- Automatic fallback to other enabled providers when a provider request fails.
- Build and manually run deterministic workflows that create tasks or update task statuses.
- Require human approval for selected employees and approve/reject their generated results.
- Dashboard metrics for employees, tasks, and pending approvals.

## Local development

Use Python 3.11+ and Node.js 20+.

Backend (PowerShell):

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
uvicorn app.main:app --reload
```

Frontend (in a second terminal):

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. The API docs are at `http://127.0.0.1:8000/docs`.

The backend creates `sturm.db` and a default local workspace on first start. Provider credentials added through the UI are encrypted before database storage. Locally, a vault key is generated in `backend/.sturm-vault.key`; protect it together with database backups. For deployments, set `CREDENTIALS_ENCRYPTION_KEY` through the hosting platform's secret manager and back it up securely.

## AI providers

Open **AI Providers** in the dashboard and provide a provider name, OpenAI-compatible API base URL, API key, and model name. The initial gateway supports chat-completions-compatible APIs. It does not yet provide native adapters for every vendor-specific feature.

- `GET /api/v1/ai/providers` — safe provider metadata; no secrets.
- `POST /api/v1/ai/providers` — connect and encrypt a provider credential.
- `PATCH /api/v1/ai/providers/{id}` — update provider settings or rotate its key.
- `DELETE /api/v1/ai/providers/{id}` — remove a workspace provider.
- `POST /api/v1/ai/chat` — send a chat request through provider routing.

## Main API

- `GET/POST /api/v1/employees` — list and create employees.
- `GET /api/v1/employees/templates` and `POST /api/v1/employees/templates/{template_id}` — browse and add starter employees.
- `PATCH/DELETE /api/v1/employees/{id}` — update or remove employees.
- `GET/POST /api/v1/tasks` — list and create tasks.
- `PATCH /api/v1/tasks/{id}` — update task assignment/status.
- `POST /api/v1/tasks/{id}/run` — execute a task using its assigned AI employee.
- `GET/POST /api/v1/workflows` — list and create deterministic workflows.
- `POST /api/v1/workflows/{id}/run` — execute a workflow.
- `GET /api/v1/workflows/{id}/runs` — view execution history.
- `GET /api/v1/approvals` — list pending human reviews.
- `POST /api/v1/approvals/{id}/decision` — approve or reject a result.
- `GET /api/v1/dashboard/summary` — workspace metrics.

## Current MVP boundaries

This is a local, single-workspace MVP foundation, not a production multi-tenant SaaS yet. Authentication, organization membership, database migrations, provider usage metering/billing, streaming, native vendor-specific adapters, external integrations, agent tool execution, scheduled workflow triggers, and a full audit log remain future work. The workflow engine currently supports a deliberately small set of safe database actions.
