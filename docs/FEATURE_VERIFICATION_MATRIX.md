# Feature Verification Matrix — FraudGraph

| Feature | UI | Backend | Database | Tests | Final Status |
|---|---|---|---|---|---|
| **Analyst Auth & RBAC** | `LoginView.tsx` (demo buttons gated by `/health.demo_mode`), `App.tsx` | `auth_routes.py`, `security.py` (per-user 16B PBKDF2 salt, DB re-validation, login rate-limit) | `analyst_users` (`is_active`) | `test_health_auth_and_unique_salts`, `test_viewer_rbac_across_mutating_endpoints`, E2E | **Verified** |
| **Overview KPIs** | 5 KPI cards + dynamic Neo4j/ML/mode badge (`App.tsx`) | `GET /api/v1/overview` (`routes.py`) | `transactions`, `fraud_cases` | `test_health_auth_and_unique_salts`, E2E | **Verified** |
| **Single Transaction Ingestion** | `IngestPanel.tsx` (currency, category, finite amount check, loading/error states) | `POST /api/v1/transactions/ingest` (`routes.py`, `ingestion.py`) | `transactions`, `entities`, `fraud_cases` (FKs + CheckConstraints) | `test_input_validation_and_duplicate_conflict`, E2E | **Verified** |
| **Atomic Batch Ingestion** | `Batch JSON` mode in `IngestPanel.tsx` | `POST /api/v1/transactions/batch` (single commit + rollback + graph rebuild) | `transactions` | `test_batch_ingest_atomicity_and_transactions_query`, E2E | **Verified** |
| **Transaction Querying** | `TransactionFeed.tsx` (`min_score` filter) | `GET /api/v1/transactions` (`limit`, `offset`, `min_score`) | `transactions` | `test_batch_ingest_atomicity_and_transactions_query`, E2E | **Verified** |
| **Entity Resolution & Clustering** | `GraphExplorer.tsx` | `_resolve_entity`, `_merge_cluster` (`ingestion.py`) | `entities.cluster_id` | `test_cluster_merge_unifies_prior_members_and_subgraph` | **Verified** |
| **Dual Neo4j + NetworkX Engine** | `GraphExplorer.tsx` (concentric rings, engine badge) | `graph_engine.py` (`RLock`, <=3-hop BFS, cached PageRank), `neo4j_sync.py` | Neo4j `:Account`, `:Device`, `:IpAddress` + NetworkX | `test_three_hop_cycle_vs_four_hop_cycle`, `test_cluster_merge...`, E2E | **Verified** |
| **Explainable ML Scoring** | `CaseDetailPanel.tsx` | `anomaly_scorer.py` (DB recalibration, `is_watchlisted`, `pagerank`) | `transactions.explanation` | `test_batch_ingest_atomicity...`, `test_case_patch...` | **Verified** |
| **Case Management & Feedback** | `CaseDetailPanel.tsx` (`Investigate`, `Confirm Fraud`, `False Positive`, `Keep Watch`, confidence input) | `case_routes.py` (`joinedload`, `PATCH /cases/{id}`, deduplicated `POST /feedback`) | `fraud_cases`, `analyst_feedback` (`uq_feedback_case_analyst`) | `test_case_patch_false_positive_modifier_and_feedback_dedup`, E2E (with reload) | **Verified** |
| **Kafka Event Streaming** | N/A | `kafka_stream.py` (`KAFKA_ENABLED=false` by default) | N/A | Disabled in test env | **Optional Producer Stub** |
