"""
VendorPulse - Coordinator authentication.

POST /api/auth/register   create an account and sign in
POST /api/auth/login      sign in, returns a bearer token (valid 30 days)
GET  /api/auth/me         current user
POST /api/auth/logout     revoke the current token

Tokens are random 256-bit strings; only their SHA-256 hash is stored. Passwords are hashed
with PBKDF2-SHA256 (200k iterations, per-user salt).
"""

import re
import threading
import time
from collections import defaultdict, deque
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel, Field, field_validator

from ..core.database import EmailTaken, db_client

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
LOGIN_ATTEMPTS_PER_10_MIN = 10
_attempts: Dict[str, deque] = defaultdict(deque)
_attempts_lock = threading.Lock()


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str
    password: str = Field(min_length=8, max_length=128)
    organization: Optional[str] = Field(None, max_length=120)

    @field_validator("email")
    @classmethod
    def valid_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("Enter a valid email address")
        return v


class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    name: str
    organization: Optional[str]
    created_at: str


class AuthResponse(BaseModel):
    token: str
    user: UserOut


def _rate_limit(key: str):
    now = time.time()
    with _attempts_lock:
        q = _attempts[key]
        while q and now - q[0] > 600:
            q.popleft()
        if len(q) >= LOGIN_ATTEMPTS_PER_10_MIN:
            raise HTTPException(status_code=429, detail="Too many attempts. Try again in a few minutes.")
        q.append(now)


def _bearer(authorization: Optional[str]) -> Optional[str]:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip() or None
    return None


def current_user(authorization: Optional[str] = Header(None)) -> Dict[str, Any]:
    """FastAPI dependency: requires a valid `Authorization: Bearer <token>` header."""
    token = _bearer(authorization)
    user = db_client.user_for_token(token) if token else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please sign in again.",
                            headers={"WWW-Authenticate": "Bearer"})
    return user


@router.post("/register", response_model=AuthResponse, status_code=201)
def register(body: RegisterRequest, request: Request):
    _rate_limit(f"register:{request.client.host if request.client else '?'}")
    try:
        user = db_client.create_user(body.email, body.name, body.organization, body.password)
    except EmailTaken:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    return {"token": db_client.create_session(user["id"]), "user": user}


@router.post("/login", response_model=AuthResponse)
def login(body: LoginRequest, request: Request):
    _rate_limit(f"login:{body.email.strip().lower()}")
    user = db_client.authenticate(body.email, body.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    return {"token": db_client.create_session(user["id"]), "user": user}


@router.get("/me", response_model=UserOut)
def me(user: Dict[str, Any] = Depends(current_user)):
    return user


@router.post("/logout", status_code=204)
def logout(authorization: Optional[str] = Header(None)):
    token = _bearer(authorization)
    if token:
        db_client.delete_session(token)
