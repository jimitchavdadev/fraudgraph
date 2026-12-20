# Database Schema — FraudGraph

- **PostgreSQL 16** tables:
  - `analyst_users`: RBAC roles (`LEAD_ANALYST`, `ANALYST`, `VIEWER`).
  - `entities`: Canonical `ACCOUNT`, `DEVICE`, `IP` nodes with `cluster_id`, `risk_modifier`, `is_watchlisted`.
  - `transactions`: Ingested events (`external_tx_id` unique), `anomaly_score`, `risk_band`, `explanation` JSON.
  - `fraud_cases`: Linked 1-to-1 to high-risk `transactions` with `status` and `analyst_verdict`.
  - `analyst_feedback`: Append-only verdict records driving entity risk calibration.
- **Neo4j Graph Model**:
  - Nodes: `:Account`, `:Device`, `:IpAddress`
  - Relationships: `[:TRANSFERRED_TO]`, `[:USED_DEVICE]`, `[:FROM_IP]`
