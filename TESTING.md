# Testing Strategy & Evidence — FraudGraph

- **Pytest (PostgreSQL 16)**: `3 passed`, **89%** coverage (`550` statements). Covers entity resolution, circular transfer detection, IsolationForest + graph scoring, RBAC viewer restrictions, and analyst feedback loop.
- **Frontend Build**: `tsc --noEmit` and `vite build` exited `0`.
- **Playwright E2E**: `1 passed` against live FastAPI + PostgreSQL 16 + Vite preview.
