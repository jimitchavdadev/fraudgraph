# Code Quality Report — FraudGraph

## Structural & Modularity Compliance
- **200-Line Source File Rule:** Verified **0** source files exceed 200 lines across all backend Python and frontend TypeScript/React files (largest file: `frontend/src/App.tsx` at **184** lines; `backend/app/services/graph_engine.py` at **155** lines; `frontend/src/components/CaseDetailPanel.tsx` at **169** lines).
- **Clean Responsibility Splits:**
  - `backend/app/api/case_routes.py` extracted from `routes.py` for case triage & feedback.
  - `backend/app/services/neo4j_sync.py` extracted from `graph_engine.py` for Bolt driver lifecycle, `UNWIND` batch writes, and Cypher neighbor queries.
  - `frontend/src/components/LoginView.tsx` and `TransactionFeed.tsx` extracted from `App.tsx`.
- **Performance & Concurrency:**
  - `threading.RLock()` protects all `nx.MultiDiGraph` mutations and reads.
  - Replaced per-transaction full-graph copy + global `nx.pagerank` with zero-copy `to_undirected(as_view=True)`, bounded 2-hop return BFS, and cached PageRank.
  - Eliminated N+1 query in `GET /cases` via `joinedload(FraudCase.transaction)`.
- **Build & Artifact Hygiene:** Removed `backend/test_fraudgraph.db`, `backend/.coverage`, and untracked `frontend/tsconfig.tsbuildinfo`. `tsc --noEmit` and `vite build` exit `0`.
