# Defect Register — FraudGraph

| ID | Severity | Defect | Baseline Evidence | Remediation | Status |
|---|---|---|---|---|---|
| P0-1 | Critical | Thread-unsafe NetworkX singleton & non-atomic DB/graph mutations | `graph_engine.py`, `ingestion.py` | Added `threading.RLock()` in `graph_engine.py`; DB rollback triggers `rebuild_from_db(db)` | Fixed |
| P1-1 | High | Static global password salt (`fraudgraph-scrypt-v1`) | `security.py:13` (`identical_hashes=3` in DB) | Per-user 16-byte random salt (`pbkdf2_hmac` sha256) | Fixed |
| P1-2 | High | Hardcoded prod JWT secret & unconditional demo seeding | `config.py:14,16` | Production `jwt_secret` >=32 char guard; `seed_demo_on_start=False` default; login gated by `demo_mode` | Fixed |
| P1-3 | High | `IsolationForest` trained only on synthetic random data | `anomaly_scorer.py:15-26` | Added `recalibrate_from_db(db)` on startup, batch, and feedback | Fixed |
| P1-4 | High | Neo4j startup race & write-only integration | `docker-compose.yml`, `graph_engine.py` | Added `neo4j` `service_healthy` wait, 30s reconnect cooldown, `UNWIND` batch sync, Cypher neighbor query | Fixed |
| P1-5 | High | Unhandled promise rejections / silent UI failures | `CaseDetailPanel.tsx`, `App.tsx` | Added `try/catch`, `role="alert"` banners, loading/disabled states | Fixed |
| P1-6 | High | `_merge_cluster` stranded prior cluster members | `ingestion.py:27-33` | SQL `UPDATE` unifies all entities in `old_clusters` | Fixed |
| P1-7 | High | Non-atomic batch ingest & silent duplicate payload mismatch | `routes.py:63-73`, `ingestion.py:37` | Single batch commit with rollback; `409 Conflict` on mutated duplicate `external_tx_id` | Fixed |
| P1-8 | High | `FALSE_POSITIVE` negative `risk_modifier` erased by `max()` + unbounded stacking | `ingestion.py:89`, `routes.py:138` | `_net_risk_modifier` (`pos + neg`) preserves negative modifiers; `uq_feedback_case_analyst` prevents stacking | Fixed |
| P1-9 | High | 4-hop cycle off-by-one & O(N*(V+E)) PageRank per tx | `graph_engine.py:118-137` | Bounded 2-hop return BFS (`<=3`-hop cycle); zero-copy `as_view=True`; cached PageRank | Fixed |
| P2-1 | Medium | N+1 lazy load on `GET /cases` | `routes.py:98` | `joinedload(FraudCase.transaction)` in `case_routes.py` | Fixed |
| P2-2 | Medium | Missing DB FKs & CheckConstraints | `models/fraud.py` | Added `ForeignKey("entities.id")`, `CheckConstraint`s, `UniqueConstraint` | Fixed |
| P2-3 | Medium | JWT not re-validated against DB | `security.py:30-39` | `get_current_analyst` queries `AnalystUser` & `is_active` | Fixed |
| P2-4 | Medium | Missing rate limiting on `/auth/login` | `auth_routes.py` | Sliding-window `enforce_login_rate_limit` (429) | Fixed |
| P2-5 | Medium | Unencoded `source_account` in subgraph URL | `App.tsx:38` | `encodeURIComponent(active.transaction.source_account)` | Fixed |
| P2-6 | Medium | Unused endpoints (`batch`, `GET /transactions`, `PATCH /cases/{id}`) | `routes.py`, UI | All wired in `IngestPanel`, `TransactionFeed`, `CaseDetailPanel` | Fixed |
| P2-7 | Medium | Dead `is_watchlisted`, `pagerank`, `merchant_category`, `currency` | `models/fraud.py`, UI | Wired `is_watchlisted` & `pagerank` in `anomaly_scorer.py`; rendered category/currency in UI | Fixed |
| P2-8 | Medium | Weak validation (`NaN`, blank IDs, invalid IP, bogus `status`) | `schemas/fraud.py` | `allow_inf_nan=False`, IP/currency/non-blank validators, `CaseStatus` Literal | Fixed |
| P2-10 | Medium | Stale state on sign-out & hardcoded demo badge | `App.tsx` | State cleared on sign-out; dynamic status badge | Fixed |
| P3-2/3/4 | Low | Nginx headers, CORS `*`, tracked `.tsbuildinfo`, SVG collisions, favicon 404 | `nginx.conf`, `main.py`, `GraphExplorer.tsx`, `index.html` | Security headers, explicit CORS methods/headers, concentric SVG layout, inline SVG favicon | Fixed |
