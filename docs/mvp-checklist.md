# STURM Local MVP Checklist

## Included in the local MVP

- [x] FastAPI backend and Next.js dashboard foundation.
- [x] Persistent default workspace using SQLite, with a configurable database URL.
- [x] Ten starter AI employee templates and custom employee creation.
- [x] Employee pause/resume, provider preference, model override, and human-review policy.
- [x] Task creation, assignment, status tracking, AI execution, and saved output.
- [x] Workspace provider connection, encrypted credential storage, default selection, removal, and API key rotation endpoint.
- [x] Provider fallback when a configured provider request fails.
- [x] Deterministic workflow creation, pause/resume, manual execution, and run history.
- [x] Human approval queue for employees configured to require review.
- [x] Live dashboard metrics and API documentation.
- [x] Backend API, encryption, and workflow validation tests authored.

## Not yet included

- [ ] Runtime test pass on the developer's Windows computer.
- [ ] Production authentication, sessions, and organization membership.
- [ ] Multi-tenant data isolation and role-based access control.
- [ ] Database migrations and backup/restore tooling.
- [ ] Native vendor-specific provider adapters, streaming, quota classification, and cost metering.
- [ ] AI employee tool execution and AI Manager orchestration.
- [ ] External integrations and permission-scoped actions.
- [ ] Scheduled workflow triggers, branching, and retries.
- [ ] Full audit log, rate limiting, monitoring, and production deployment hardening.

## Release rule

Do not describe this local MVP as production-ready or expose it as a public multi-tenant service until the unchecked security and deployment work is complete. Runtime tests should be run only after the MVP implementation and review phase is finished.
