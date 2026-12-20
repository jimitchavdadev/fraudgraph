# Codebase Guide — FraudGraph: Financial Fraud Intelligence (F02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Directory & File Inventory
Total tracked source/config files (excluding `node_modules`, `.next`, `.git`, build caches): **59**

```text
.dockerignore
.env.example
.gitignore
API.md
CHANGELOG.md
DATABASE.md
DECISIONS.md
DEPLOYMENT.md
DEVELOPMENT.md
PROJECT_STATUS.md
README.md
ROADMAP.md
SYSTEM_DESIGN.md
TESTING.md
docker-compose.yml
backend/.coverage
backend/Dockerfile
backend/pytest.ini
backend/requirements.txt
backend/test_fraudgraph.db
backend/app/__init__.py
backend/app/main.py
backend/app/api/__init__.py
backend/app/api/auth_routes.py
backend/app/api/routes.py
backend/app/core/__init__.py
backend/app/core/config.py
backend/app/core/database.py
backend/app/core/security.py
backend/app/models/__init__.py
backend/app/models/fraud.py
backend/app/schemas/__init__.py
backend/app/schemas/fraud.py
backend/app/services/__init__.py
backend/app/services/anomaly_scorer.py
backend/app/services/graph_engine.py
backend/app/services/ingestion.py
backend/app/services/kafka_stream.py
backend/app/services/seed_demo.py
backend/tests/test_fraudgraph.py
frontend/Dockerfile
frontend/index.html
frontend/nginx.conf
frontend/package-lock.json
frontend/package.json
frontend/playwright.config.ts
frontend/tsconfig.json
frontend/tsconfig.tsbuildinfo
frontend/vite.config.ts
frontend/src/App.tsx
frontend/src/api.ts
frontend/src/index.css
frontend/src/main.tsx
frontend/src/types.ts
frontend/src/vite-env.d.ts
frontend/src/components/CaseDetailPanel.tsx
frontend/src/components/GraphExplorer.tsx
frontend/src/components/IngestPanel.tsx
frontend/tests/e2e/fraudgraph.spec.ts
```

## 2. Entry Points & Key Files
- **Frontend entry/pages:**
- `frontend/src/App.tsx`
- **Test suites:**
- `backend/test_fraudgraph.db`
- `backend/tests/test_fraudgraph.py`
- `frontend/tests/e2e/fraudgraph.spec.ts`

## 3. Dependency Management
- **Backend packages:** PyJWT, fastapi, httpx, kafka-python-ng, neo4j, networkx, numpy, psycopg[binary], pydantic, pydantic-settings, pytest, pytest-cov, scikit-learn, sqlalchemy, uvicorn[standard]
- **Frontend packages:** @playwright/test, @tailwindcss/vite, @types/react, @types/react-dom, @vitejs/plugin-react, lucide-react, react, react-dom, tailwindcss, typescript, vite
