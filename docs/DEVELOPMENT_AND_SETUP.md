# Development and Setup — FraudGraph: Financial Fraud Intelligence (F02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Environment Variables (`.env.example`)
- `DATABASE_URL`
- `NEO4J_URI`
- `NEO4J_USERNAME`
- `NEO4J_PASSWORD`
- `NEO4J_DATABASE`
- `KAFKA_BOOTSTRAP_SERVERS`
- `KAFKA_ENABLED`
- `JWT_SECRET`
- `CORS_ORIGINS`
- `VITE_API_URL`

## 2. Setup Instructions (from `README.md`)
# FraudGraph — Financial Fraud Intelligence

FraudGraph helps fraud analysts investigate suspicious transaction patterns, resolve shared device/IP clusters, score anomalies with explainable drivers, and manage case verdicts with closed-loop feedback.

## Features
- **Transaction Ingestion**: Real-time single & batch REST ingestion with optional Apache Kafka topic streaming (`fraud.transactions`).
- **Entity Resolution**: Maps `Account`, `Device`, and `IpAddress` entities into unified clusters.
- **Graph Analytics & Visualization**: Dual Neo4j Cypher + NetworkX graph engine computing connected components, shared device/IP fan-out, PageRank, and <=3-hop circular transfer loops, rendered in an interactive SVG subgraph explorer.
- **Explainable Anomaly Scoring**: `scikit-learn` `IsolationForest` combined with graph topology signals produces 0-100 risk scores and itemized signal contributions.
- **Case Management & Analyst Feedback**: Auto-opens `OPEN` cases for alerts >= 55.0 and feeds analyst verdicts (`CONFIRMED_FRAUD`, `FALSE_POSITIVE`) back into entity risk modifiers.

## Quick Start
```bash
cp .env.example .env
docker compose up --build
```
Demo analysts (`DemoPass123!`): `lead@fraudgraph.demo`, `analyst@fraudgraph.demo`, `reviewer@fraudgraph.demo`.

