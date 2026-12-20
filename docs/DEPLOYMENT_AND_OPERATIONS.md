# Deployment and Operations — FraudGraph: Financial Fraud Intelligence (F02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Containerized Infrastructure
`docker-compose.yml` images:
- `apache/kafka:3.9.0`
- `neo4j:5.26-community`
- `postgres:16-alpine`

## 2. Health Checks & Monitoring
- Backend exposes health endpoints (e.g., `/api/health` or `/health`) and structured logs.
- Production orchestration beyond local Docker Compose (e.g., managed cloud DB, autoscaling) is `PLANNED` unless a `k8s/` manifest is present.
