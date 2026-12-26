from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    enforce_login_rate_limit,
    get_current_analyst,
    verify_password,
)
from app.models.fraud import AnalystUser
from app.schemas.fraud import LoginRequest

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    enforce_login_rate_limit(request, payload.email)
    user = db.query(AnalystUser).filter_by(email=payload.email.strip().lower()).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_access_token(user.email, user.role)
    return {
        "access_token": token,
        "user": {"email": user.email, "full_name": user.full_name, "role": user.role},
    }


@router.get("/me")
def me(analyst: dict = Depends(get_current_analyst), db: Session = Depends(get_db)):
    user = db.query(AnalystUser).filter_by(email=analyst["email"]).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=404, detail="Analyst not found")
    return {"email": user.email, "full_name": user.full_name, "role": user.role}
