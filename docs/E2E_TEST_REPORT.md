# E2E Test Report — FraudGraph

**Runner:** Playwright `@playwright/test` with Chromium (`chromium-1243`)  
**Target:** Built Vite preview (`http://127.0.0.1:29102`) -> FastAPI (`http://127.0.0.1:28102`) -> PostgreSQL 16 (`25102`) + Neo4j 5 (`27687`)  
**Result:** **1 passed** (`4.8s`), **0** console/page errors, **0** horizontal overflow.

## Verified Scenarios (`frontend/tests/e2e/fraudgraph.spec.ts`)
1. **Authentication & Error Alert:** Invalid password triggers `401` and renders `role="alert"` (`Invalid credentials`); `LEAD` login loads overview KPIs, dynamic workspace badge, SVG subgraph, and explainable alert drivers.
2. **Validation & Single Ingest:** Negative amount (`-5`) blocked client-side with `role="alert"`; valid `9100` transfer scores and opens an alert case.
3. **Batch JSON Ingest:** `Batch JSON` mode submits array payload to `POST /api/v1/transactions/batch` and reports ingested count.
4. **Case Triage & Reload Persistence:** `Investigate` (`PATCH /api/v1/cases/{id}`) transitions status to `INVESTIGATING`; `Confirm Fraud` (`POST /api/v1/cases/{id}/feedback`) records `CONFIRMED_FRAUD`; `page.reload()` confirms persistence from PostgreSQL.
5. **Transaction Feed:** `Transactions` tab queries `GET /api/v1/transactions` with `Min Score` filter.
6. **Sign Out & RBAC:** Sign out clears session; `REVIEWER` (`VIEWER` role) sees read-only workspace with ingest and verdict controls hidden.
7. **Responsive Viewports:** Verified `1280x800` (`test-results/e2e-desktop-1280.png`), `768x1024` (`test-results/e2e-tablet-768.png`), and `375x812` (`test-results/e2e-mobile-375.png`).
