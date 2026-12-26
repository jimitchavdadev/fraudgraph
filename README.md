# FraudGraph — Financial Fraud Intelligence

FraudGraph helps fraud analysts investigate suspicious transaction patterns, resolve shared device/IP clusters, score anomalies with explainable drivers, and manage case verdicts with closed-loop feedback.

## Features
- **Transaction Ingestion**: Real-time single & atomic batch REST ingestion (`POST /api/v1/transactions/ingest`, `POST /api/v1/transactions/batch`) with optional Apache Kafka producer streaming (`fraud.transactions`).
- **Entity Resolution**: Maps `Account`, `Device`, and `IpAddress` entities into unified clusters across connected components.
- **Graph Analytics & Visualization**: Thread-safe NetworkX `MultiDiGraph` synchronized with Neo4j Bolt storage (`Neo4jSync`), computing connected components, shared device/IP fan-out, cached PageRank, and <=3-hop circular transfer loops, rendered in an interactive SVG subgraph explorer.
- **Explainable Anomaly Scoring**: `scikit-learn` `IsolationForest` (recalibrated from persisted PostgreSQL transactions) combined with graph topology signals, watchlisted entity flags, and net analyst risk modifiers produces 0–100 risk scores and itemized signal contributions.
- **Case Management & Analyst Feedback**: Auto-opens `OPEN` cases for alerts >= 55.0, supports `PATCH /api/v1/cases/{id}` triage, and deduplicated analyst feedback (`CONFIRMED_FRAUD`, `FALSE_POSITIVE`, `SUSPICIOUS_KEEP_WATCH`) with model recalibration.

## Quick Start
```bash
cp .env.example .env
# Set SEED_DEMO_ON_START=true for local demo accounts
docker compose up --build
```
When `SEED_DEMO_ON_START=true`, demo analysts (`DemoPass123!`): `lead@fraudgraph.demo`, `analyst@fraudgraph.demo`, `reviewer@fraudgraph.demo`.
