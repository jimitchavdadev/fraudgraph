# API and Integrations — FraudGraph: Financial Fraud Intelligence (F02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. API Architecture
JSON-over-HTTP REST API serving the frontend application and automated test clients.

## 2. Detected Endpoints
- `POST /login`
- `GET /me`
- `GET /health`
- `GET /overview`
- `POST /transactions/ingest`
- `POST /transactions/batch`
- `GET /transactions`
- `GET /cases`
- `PATCH /cases/{case_id}`
- `POST /cases/{case_id}/feedback`
- `GET /graph/subgraph/{entity_id}`

## 3. Validation & Error Responses
- Malformed JSON or missing required parameters return `400 Bad Request` or `422 Unprocessable Entity`.
- Missing resources return `404 Not Found`.
