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
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -e .
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

The backend health endpoint is available at `/api/v1/health`.

## Current status

Foundation scaffold. Authentication, persistence, agent execution, integrations, and approval workflows are not implemented yet.
