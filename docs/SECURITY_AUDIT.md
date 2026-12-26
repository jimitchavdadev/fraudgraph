# Security Audit — FraudGraph

## Findings & Remediations
1. **Password Hashing (P1-1):** Replaced static salt `"fraudgraph-scrypt-v1"` with per-user 16-byte `secrets.token_hex(16)` salt + PBKDF2-HMAC-SHA256 (`120,000` iterations, `pbkdf2_sha256$<iters>$<salt>$<digest>`). Verified all 3 seeded accounts produce distinct hashes.
2. **JWT Secret & Demo Seeding (P1-2):** Removed hardcoded production JWT secret fallback (`Settings._validate_jwt_secret` enforces `>= 32` chars when `ENVIRONMENT=production`, ephemeral random in dev). Changed `seed_demo_on_start` default to `False` and gated UI demo buttons on `/api/v1/health.demo_mode`.
3. **Live DB Session Re-Validation (P2-3):** `get_current_analyst` now validates `sub` claim and checks `AnalystUser.is_active` and live `role` in PostgreSQL on every request.
4. **Brute-Force Protection (P2-4):** Added sliding-window `enforce_login_rate_limit` on `POST /api/v1/auth/login` returning `429 Too Many Requests`.
5. **Input Validation & Injection Guards (P2-8):** Enforced `allow_inf_nan=False`, non-blank stripped identifiers, `ipaddress.ip_address` validation, currency code validation, and `CaseStatus` `Literal` enum.
6. **CORS & HTTP Headers (P3-2):** Restricted `CORSMiddleware` to explicit `GET, POST, PATCH, OPTIONS` and `Authorization, Content-Type`. Added `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and `Content-Security-Policy` in `frontend/nginx.conf`.
7. **RBAC:** `VIEWER` role verified `403 Forbidden` across `POST /transactions/ingest`, `POST /transactions/batch`, `PATCH /cases/{id}`, and `POST /cases/{id}/feedback`.
