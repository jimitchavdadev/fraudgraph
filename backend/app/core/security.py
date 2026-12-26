from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
import threading
import time
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.models.fraud import AnalystUser

security = HTTPBearer(auto_error=False)
_PBKDF2_ITERS = 120_000
_RATE_LOCK = threading.Lock()
_LOGIN_ATTEMPTS: dict[str, deque[float]] = defaultdict(deque)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), _PBKDF2_ITERS).hex()
    return f"pbkdf2_sha256${_PBKDF2_ITERS}${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    try:
        iters = int(parts[1])
    except ValueError:
        return False
    salt, expected = parts[2], parts[3]
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), iters).hex()
    return hmac.compare_digest(digest, expected)


def create_access_token(email: str, role: str) -> str:
    payload = {
        "sub": email,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=8),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def enforce_login_rate_limit(request: Request, email: str, max_attempts: int = 20, window_s: int = 60) -> None:
    client_ip = request.client.host if request.client else "unknown"
    key = f"{client_ip}:{email.strip().lower()}"
    now = time.monotonic()
    with _RATE_LOCK:
        q = _LOGIN_ATTEMPTS[key]
        while q and now - q[0] > window_s:
            q.popleft()
        if len(q) >= max_attempts:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many login attempts; retry shortly",
            )
        q.append(now)


def get_current_analyst(
    creds: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> dict:
    if not creds:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=["HS256"])
        email = payload.get("sub")
        if not email or not isinstance(email, str):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token claims")
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc

    user = db.query(AnalystUser).filter_by(email=email).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Analyst account inactive or missing")
    return {"email": user.email, "role": user.role}


def require_investigator(analyst: dict = Depends(get_current_analyst)) -> dict:
    if analyst["role"] not in {"LEAD_ANALYST", "ANALYST"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Read-only reviewer role")
    return analyst
