# STURM

**AI Employee & Automation Platform**

STURM helps individuals and organizations design, run, supervise, and improve workflows with AI agents and deterministic automations.

## Product principles

- **Provider-independent AI:** users can connect and switch between supported model providers.
- **AI is optional:** core workflows, rules, integrations, and manual controls must remain usable without an AI provider.
- **Human control:** sensitive actions require explicit permissions and approval.
- **Secure by default:** least-privilege access, audit trails, and isolated credentials.
- **Progressive automation:** start with visible, reviewable steps; expand autonomy only when authorized.

## Initial architecture

- `frontend/`: Next.js + TypeScript web application.
- `backend/`: FastAPI service and application API.
- `docs/`: architecture decisions and product documentation.

## Local development

Backend:

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e .
uvicorn app.main:app --reload
```

Frontend (in a second terminal):

```bash
cd frontend
npm install
npm run dev
```

The backend health endpoint is available at `/api/v1/health`.

## AI Gateway (optional)

Copy `backend/.env.example` to `backend/.env` and replace the sample key/model with credentials for an OpenAI-compatible API. You can list multiple providers in `AI_PROVIDERS_JSON`; STURM tries the selected/default provider first and then the remaining enabled providers if a request fails.

- `GET /api/v1/ai/providers` returns safe provider metadata only.
- `POST /api/v1/ai/chat` sends a chat request through the gateway.
- API keys stay in the backend environment and are never returned by the provider-list endpoint.
- The gateway is optional; the health API and frontend can run without any AI provider configured.

Example request:

```json
{
  "messages": [
    {"role": "user", "content": "Hello from STURM"}
  ]
}
```

## Current status

Repository foundation and first provider-neutral AI gateway endpoints are implemented. Authentication, persistent credential storage, agent execution, integrations, and approval workflows are not implemented yet. The gateway currently targets OpenAI-compatible chat-completions endpoints; native provider adapters and model-specific features will be added behind the same internal interface.
