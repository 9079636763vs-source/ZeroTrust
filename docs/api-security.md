# API Security

Dashboard authentication uses a signed, expiring bearer token. Supported roles are `ADMIN`, `SOC_ANALYST`, and `VIEWER`.

Failed-login throttling is stored in SQLite under a keyed client identifier and reserved in an immediate transaction, so app workers sharing the database use the same configured limit without storing raw client addresses.

- Login: `POST /api/auth/login`
- Logout: `POST /api/auth/logout`
- Viewer: read permitted dashboard and security metrics.
- SOC analyst: review security events, approvals, audit records, and run evaluation.
- Admin: manage policies, agent status, reload policy, and review approvals.

Agent tool requests use separate agent identity and simulated token credentials through `/api/broker/request` or MCP `tools/call`. A dashboard bearer token is not proof of agent identity.

Agent listing and validation responses do not expose agent credentials. Agent validation also requires an authenticated ADMIN or SOC_ANALYST session to avoid unauthenticated credential-validity probing. Authorization is enforced by FastAPI dependencies on the backend.
