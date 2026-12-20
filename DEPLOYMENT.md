# Deployment Guide — FraudGraph

- `backend/Dockerfile`: Python 3.12 non-root Uvicorn container on port 8000 with `/api/v1/health` probe.
- `frontend/Dockerfile`: Node 22 build -> Nginx 1.27 static SPA runtime on port 80.
- Production requires `DATABASE_URL`, `NEO4J_URI`, `NEO4J_PASSWORD`, `JWT_SECRET`, and `SEED_DEMO_ON_START=false`.
