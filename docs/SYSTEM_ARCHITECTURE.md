# System Architecture — FraudGraph: Financial Fraud Intelligence (F02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Architectural Style
FraudGraph: Financial Fraud Intelligence follows a decoupled client-server architecture with a dedicated API backend, persistent datastore(s), and an interactive frontend client.

## 2. High-Level Architecture Diagram
```mermaid
flowchart LR
    User["User / Operator"] --> UI["Frontend Client (@playwright/test, @tailwindcss/vite, @types/react)"]
    UI -->|HTTP / JSON| API["Backend Service (PyJWT, fastapi, httpx)"]
    API --> DB["Data Store (apache/kafka:3.9.0, neo4j:5.26-community, postgres:16-alpine)"]
```

## 3. Component Responsibilities
- **Frontend:** Located in `frontend/src/App.tsx`, handles user workflows, forms, and live API state rendering.
- **Backend API:** Exposes REST/HTTP endpoints (11 detected) and executes domain logic.
- **Database & Infrastructure:** Provisioned via `docker-compose.yml` (apache/kafka:3.9.0, neo4j:5.26-community, postgres:16-alpine).

## 4. Error Handling & Recovery
- Input validation errors return HTTP `400` / `422` JSON responses.
- Database schema initialization is idempotent on startup or migration execution.
