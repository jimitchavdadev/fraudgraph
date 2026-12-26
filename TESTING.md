# Testing Strategy & Evidence — FraudGraph

- **Pytest (PostgreSQL 16 + Neo4j 5)**: `8 passed`, **91%** coverage (`787` statements). Covers per-user PBKDF2 salts, production JWT guard, RBAC across all mutating endpoints, strict Pydantic validation, duplicate/conflict handling, <=3-hop vs 4-hop cycle detection, atomic batch ingestion, `PATCH /cases/{id}`, `FALSE_POSITIVE` negative modifier preservation, feedback deduplication, cluster merging, and DB ML recalibration.
- **Frontend Build**: `tsc --noEmit` and `vite build` exited `0`.
- **Playwright E2E**: `1 passed` against live FastAPI + PostgreSQL 16 + Neo4j 5 + Vite preview (`1280x800`, `768x1024`, `375x812`).
