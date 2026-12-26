# FraudGraph — Financial Fraud Intelligence Platform

FraudGraph is a full-stack financial fraud investigation platform combining real-time transaction ingestion, entity resolution across accounts/devices/IPs, dual NetworkX + Neo4j graph analytics (fan-out, PageRank, `<= 3`-hop circular flow loops), `IsolationForest` anomaly scoring, and closed-loop analyst case triage.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![Neo4j](https://img.shields.io/badge/Neo4j-5.26-008CC1?logo=neo4j&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)

---

## Table of Contents

1. [Problem Statement & Value Proposition](#1-problem-statement--value-proposition)
2. [Key Capabilities](#2-key-capabilities)
3. [Application Screenshots & Visual Verification](#3-application-screenshots--visual-verification)
4. [Technology Stack](#4-technology-stack)
5. [System Architecture](#5-system-architecture)
6. [Major Workflows](#6-major-workflows)
7. [Database & Data Model](#7-database--data-model)
8. [API Overview](#8-api-overview)
9. [Authentication & Security](#9-authentication--security)
10. [Project Directory Structure](#10-project-directory-structure)
11. [Local Setup & Running the Application](#11-local-setup--running-the-application)
12. [Automated Testing & Verification Results](#12-automated-testing--verification-results)
13. [Deployment Notes](#13-deployment-notes)
14. [Limitations & Known Issues](#14-limitations--known-issues)
15. [Development Roadmap](#15-development-roadmap)
16. [Documentation Index](#16-documentation-index)
17. [Contributing](#17-contributing)

---

## 1. Problem Statement & Value Proposition

Payment fraud rings hide behind mule networks, shared devices, and circular transfers that evade single-transaction rules.

FraudGraph solves this by:
- Resolving `Account`, `Device`, and `IpAddress` entities into connected clusters (`_merge_cluster`).
- Detecting **shared device/IP fan-out**, **cached PageRank centrality**, and **exact `<= 3`-hop circular transfer loops** via thread-safe NetworkX + Neo4j `UNWIND` batch sync.
- Combining graph topology signals with **`IsolationForest`** anomaly scoring and **itemized explainable drivers**.
- Auto-opening cases (`score >= 55.0`) and feeding analyst verdicts (`CONFIRMED_FRAUD`, `FALSE_POSITIVE`, `SUSPICIOUS_KEEP_WATCH`) back into entity risk modifiers.

---

## 2. Key Capabilities

| Capability | Implementation Summary |
|---|---|
| **Single & Batch Ingestion** | `POST /api/v1/transactions` & `POST /api/v1/transactions/batch` with atomic commits, `409 Conflict` on mutated duplicate `external_tx_id`, and strict Pydantic bounds. |
| **Entity Resolution** | Clusters `source_account`, `target_account`, `device_id`, and `ip_address` across overlapping clusters. |
| **Graph Analytics & SVG Explorer** | Thread-safe (`RLock`) NetworkX graph + Neo4j `UNWIND` sync (`neo4j_sync.py`); concentric SVG subgraph explorer (`GraphExplorer.tsx`). |
| **Explainable Anomaly Scoring** | `IsolationForest` + graph signals (`AnomalyScorer`) with `recalibrate_from_db(db)` and itemized driver weights. |
| **Case Management & Feedback Loop** | Auto-creates `FraudCase` (`OPEN`), supports `PATCH /cases/{id}` (`INVESTIGATING` + notes) and deduplicated analyst verdicts (`uq_feedback_case_analyst`). |
| **RBAC & Auth** | Per-user salted `PBKDF2-HMAC-SHA256`, HS256 JWT validated against DB, login rate limit (`429`), and `VIEWER` read-only enforcement. |

---

## 3. Application Screenshots & Visual Verification

All screenshots below were captured from the live application running against PostgreSQL 16, Neo4j 5, FastAPI/Uvicorn, and React 19 (Vite).

### Sign-In Screen (`docs/assets/screenshots/login.png`)
![FraudGraph Sign-In](docs/assets/screenshots/login.png)

### Analyst Investigation Workspace & SVG Graph Explorer (`docs/assets/screenshots/dashboard.png`)
![FraudGraph Dashboard](docs/assets/screenshots/dashboard.png)

### Live Scoring, Case Investigation & Confirmed Fraud Verdict (`docs/assets/screenshots/workflow-completed.png`)
![FraudGraph Workflow Completed](docs/assets/screenshots/workflow-completed.png)

### Responsive Mobile Layout — `375x812` (`docs/assets/screenshots/mobile-dashboard.png`)
![FraudGraph Mobile](docs/assets/screenshots/mobile-dashboard.png)

| Screenshot | What It Demonstrates | Verification Reference |
|---|---|---|
| `docs/assets/screenshots/login.png` | Sign-in gate with error handling & role selection | `fraudgraph.spec.ts` step 1 |
| `docs/assets/screenshots/dashboard.png` | Alert drivers, interactive entity subgraph SVG, and case queue | `fraudgraph.spec.ts` step 1 |
| `docs/assets/screenshots/workflow-completed.png` | Scored transaction, `INVESTIGATING` notes, and `CONFIRMED_FRAUD` verdict persisted | `fraudgraph.spec.ts` steps 2–4 |
| `docs/assets/screenshots/mobile-dashboard.png` | Mobile `375x812` layout with `0` horizontal overflow | `fraudgraph.spec.ts` step 7 |

---

## 4. Technology Stack

- **Backend**: Python 3.12, FastAPI, Uvicorn, SQLAlchemy, `psycopg`, `PyJWT`
- **Graph & ML**: `networkx`, `neo4j` (5.x driver), `scikit-learn` (`IsolationForest`), `numpy`, optional `kafka-python`
- **Databases**: PostgreSQL 16 + Neo4j 5.26 Community
- **Frontend**: React 19, TypeScript, Vite, Tailwind CSS 4
- **Testing**: Pytest, `pytest-cov`, `httpx`, Playwright (Chromium)

---

## 5. System Architecture

```mermaid
flowchart LR
    UI["React 19 SPA (Vite / Nginx)"] -->|"REST + Bearer JWT"| API["FastAPI API (/api/v1)"]
    API --> Sec["security.py (PBKDF2 + JWT + Rate Limit)"]
    API --> Ingest["ingestion.py + anomaly_scorer.py"]
    Ingest --> Graph["graph_engine.py (RLock NetworkX)"]
    Graph --> Neo[("Neo4j 5.26")]
    Ingest --> PG[("PostgreSQL 16")]
    API -.->|"Optional"| Kafka["Kafka Producer (KAFKA_ENABLED)"]
```

---

## 6. Major Workflows

1. **Transaction Ingestion & Scoring**: `POST /api/v1/transactions` (or `/batch`) validates payload, resolves entity clusters, computes `IsolationForest` + graph signals (`<= 3`-hop cycle, device/IP fan-out, PageRank), commits atomically to PostgreSQL, and syncs to NetworkX/Neo4j.
2. **Subgraph Exploration**: `GET /api/v1/entities/{entity_id}/subgraph` returns connected nodes/edges rendered in the concentric SVG `GraphExplorer`.
3. **Case Triage & Closed-Loop Feedback**: Analysts move cases to `INVESTIGATING` (`PATCH /api/v1/cases/{id}`) and record verdicts (`POST /api/v1/cases/{id}/feedback`), updating entity `risk_modifier` and `is_watchlisted` and recalibrating the anomaly scorer.

---

## 7. Database & Data Model

| Table | Purpose | Key Constraints |
|---|---|---|
| `analyst_users` | Analysts & roles (`LEAD`, `ANALYST`, `VIEWER`) | Unique `email`, per-user salted `pbkdf2_sha256` |
| `entity_records` | Resolved `ACCOUNT`/`DEVICE`/`IP` nodes | `cluster_id`, `risk_modifier`, `is_watchlisted` |
| `transaction_events` | Scored transactions & driver JSON | Unique `external_tx_id`, `amount > 0` CHECK, FKs to entities |
| `fraud_cases` | Auto-opened & triaged cases | `status` (`OPEN`, `INVESTIGATING`, `CONFIRMED_FRAUD`, `FALSE_POSITIVE`, `DISMISSED`), `joinedload` |
| `analyst_feedback` | Deduplicated verdict log | `uq_feedback_case_analyst` unique constraint |

---

## 8. API Overview

| Method & Path | Auth / Role | Purpose |
|---|---|---|
| `GET /api/v1/health` | Public | PostgreSQL + optional Neo4j connectivity check |
| `POST /api/v1/auth/login` | Public (rate-limited) | Issue HS256 JWT |
| `GET /api/v1/overview` | Authenticated | KPIs, cases, entity summary |
| `GET/POST /api/v1/transactions` | Auth / `ANALYST`+ | List/filter or ingest & score single transaction |
| `POST /api/v1/transactions/batch` | `ANALYST`+ | Atomic batch transaction ingestion |
| `GET /api/v1/cases` & `PATCH /api/v1/cases/{id}` | Auth / `ANALYST`+ | List cases or update status/notes |
| `POST /api/v1/cases/{id}/feedback` | `ANALYST`+ | Record verdict & recalibrate risk modifiers |
| `GET /api/v1/entities/{id}/subgraph` | Authenticated | Retrieve entity subgraph for SVG explorer |

---

## 9. Authentication & Security

- **Password Hashing**: `PBKDF2-HMAC-SHA256` with per-user 16-byte random salts.
- **Production Guards**: `JWT_SECRET` (`>= 32` chars) required in production; `SEED_DEMO_ON_START` defaults to `false`.
- **RBAC & Hardening**: `VIEWER` blocked (`403`) from ingestion and case mutations; login rate limiter (`429`); Nginx security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).

---

## 10. Project Directory Structure

```text
fraudgraph/
├── backend/
│   ├── app/
│   │   ├── api/             # auth_routes.py, routes.py, case_routes.py
│   │   ├── core/            # config.py, security.py
│   │   ├── models/          # fraud.py
│   │   ├── schemas/         # fraud.py
│   │   └── services/        # ingestion.py, graph_engine.py, neo4j_sync.py, anomaly_scorer.py
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── api.ts
│   │   └── components/      # LoginView, GraphExplorer, IngestPanel, CaseDetailPanel, TransactionFeed
│   └── tests/e2e/fraudgraph.spec.ts
└── docs/                    # Architecture, DB, API, Security & 8 Audit Reports
```

---

## 11. Local Setup & Running the Application

```bash
cp .env.example .env
docker compose up --build
```
- Frontend: `http://localhost:3102` | Backend: `http://localhost:8102/api/v1`
- Demo analysts (`DemoPass123!` when `SEED_DEMO_ON_START=true`): `lead@fraudgraph.demo`, `analyst@fraudgraph.demo`, `reviewer@fraudgraph.demo`.

---

## 12. Automated Testing & Verification Results

| Verification Suite | Result | Scope |
|---|---|---|
| **Pytest (`backend/tests`)** | **8 passed, 0 failed (91% coverage)** | Live PG 16 + Neo4j 5: PBKDF2 salts, `<= 3`-hop cycle detection, `409` duplicate rejection, `FALSE_POSITIVE` modifier preservation, batch atomicity, RBAC |
| **Frontend Build** | **Passed (`0` errors)** | `tsc --noEmit` + `vite build` |
| **Playwright E2E (`fraudgraph.spec.ts`)** | **1 passed (4.8s)** | Invalid login, `LEAD` ingest + batch JSON + case triage + reload persistence, `VIEWER` RBAC, 3 viewports (`0` console/page errors) |

---

## 13. Deployment Notes

- Set `SEED_DEMO_ON_START=false`, `JWT_SECRET` (`>= 32` chars), explicit `CORS_ORIGINS`, and managed PostgreSQL 16 + Neo4j 5.

---

## 14. Limitations & Known Issues

- **Single-Worker NetworkX State**: In-memory NetworkX graph assumes a single backend worker process unless externalized to Neo4j-only reads.
- **Kafka Producer**: `KAFKA_ENABLED=false` by default; `kafka_stream.py` provides an optional producer hook without a built-in consumer worker.
- **Schema Management**: Uses `Base.metadata.create_all` rather than Alembic migrations.

---

## 15. Development Roadmap

- Migrate all graph traversals to Cypher queries in Neo4j for stateless horizontal API scaling.
- Add Alembic migrations and a dedicated Kafka consumer worker.

---

## 16. Documentation Index

- [AUDIT_REPORT.md](docs/AUDIT_REPORT.md) | [FINAL_QUALITY_REPORT.md](docs/FINAL_QUALITY_REPORT.md)
- [FEATURE_VERIFICATION_MATRIX.md](docs/FEATURE_VERIFICATION_MATRIX.md) | [DEFECT_REGISTER.md](docs/DEFECT_REGISTER.md)
- [SECURITY_AUDIT.md](docs/SECURITY_AUDIT.md) | [CODE_QUALITY_REPORT.md](docs/CODE_QUALITY_REPORT.md)
- [E2E_TEST_REPORT.md](docs/E2E_TEST_REPORT.md) | [REMEDIATION_REPORT.md](docs/REMEDIATION_REPORT.md)
- [SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) | [DATABASE_AND_DATA_MODEL.md](docs/DATABASE_AND_DATA_MODEL.md) | [API_AND_INTEGRATIONS.md](docs/API_AND_INTEGRATIONS.md)

---

## 17. Contributing

1. Branch from `audit/remediation` or `dev`.
2. Keep non-generated source files `<= 200` lines.
3. Run `pytest`, `tsc --noEmit && npm run build`, and Playwright E2E before opening a pull request.

## License

Copyright 2026 Jimit Chavda. Licensed under the [Apache License, Version 2.0](LICENSE).
