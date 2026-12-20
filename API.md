# API Reference — FraudGraph

Base URL: `/api/v1` (JWT Bearer auth except `/health` and `/auth/login`).

- `GET /health` — Service, PostgreSQL, and graph node/edge counts.
- `POST /auth/login` & `GET /auth/me` — Analyst authentication.
- `GET /overview` — Transaction, alert, case, and graph KPIs.
- `POST /transactions/ingest` & `POST /transactions/batch` — Ingest, resolve entities, update graph, score, and open alerts.
- `GET /transactions?min_score=0` — Query scored transactions.
- `GET /cases`, `PATCH /cases/{id}`, `POST /cases/{id}/feedback` — Case triage and feedback loop.
- `GET /graph/subgraph/{entity_id}?depth=2` — Connected ego subgraph for UI exploration.
