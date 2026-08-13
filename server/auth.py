"""
Authentication module for RedPath multi-tenant architecture.

Provides:
- API key auth for agents (X-API-Key header)
- JWT auth for dashboard users (Authorization: Bearer <token>)
- Password hashing via passlib
"""

import os
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

import database

# --- Configuration ---
JWT_SECRET = os.environ.get("REDPATH_JWT_SECRET", "redpath-dev-secret-change-in-prod")
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_HOURS = int(os.environ.get("REDPATH_JWT_EXPIRY_HOURS", "24"))

# We use a simple HMAC-based JWT to avoid heavy dependencies (python-jose).
# For production, swap to python-jose or PyJWT.
import hmac
import base64
import json

bearer_scheme = HTTPBearer(auto_error=False)


# --- Password hashing (bcrypt-free, uses PBKDF2 from stdlib) ---

def hash_password(password: str) -> str:
    """Hash a password using PBKDF2-SHA256 with random salt."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored PBKDF2 hash."""
    try:
        salt, dk_hex = stored_hash.split("$", 1)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
        return hmac.compare_digest(dk.hex(), dk_hex)
    except (ValueError, AttributeError):
        return False


# --- API Key ---

def generate_api_key() -> str:
    """Generate a random API key (returned to user once, then stored hashed)."""
    return f"rp_{secrets.token_urlsafe(32)}"


def hash_api_key(api_key: str) -> str:
    """Hash an API key using SHA-256 (fast lookup, key is already high-entropy)."""
    return hashlib.sha256(api_key.encode()).hexdigest()


# --- JWT (minimal, stdlib-only) ---

def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64url_decode(s: str) -> bytes:
    padding = 4 - len(s) % 4
    if padding != 4:
        s += "=" * padding
    return base64.urlsafe_b64decode(s)


def create_jwt(payload: dict) -> str:
    """Create a minimal HS256 JWT."""
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload_copy = {**payload, "exp": (datetime.utcnow() + timedelta(hours=JWT_EXPIRY_HOURS)).timestamp()}
    body = _b64url_encode(json.dumps(payload_copy).encode())
    signing_input = f"{header}.{body}"
    sig = hmac.new(JWT_SECRET.encode(), signing_input.encode(), hashlib.sha256).digest()
    return f"{signing_input}.{_b64url_encode(sig)}"


def decode_jwt(token: str) -> Optional[dict]:
    """Decode and verify a JWT. Returns None if invalid or expired."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        signing_input = f"{parts[0]}.{parts[1]}"
        expected_sig = hmac.new(JWT_SECRET.encode(), signing_input.encode(), hashlib.sha256).digest()
        actual_sig = _b64url_decode(parts[2])
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None
        payload = json.loads(_b64url_decode(parts[1]))
        if payload.get("exp", 0) < datetime.utcnow().timestamp():
            return None
        return payload
    except Exception:
        return None


# --- FastAPI Dependencies ---

def get_db():
    """Database session dependency."""
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_tenant_from_api_key(request: Request, db: Session = Depends(get_db)) -> database.Tenant:
    """Authenticate agent requests via X-API-Key header."""
    api_key = request.headers.get("X-API-Key")
    if not api_key:
        raise HTTPException(status_code=401, detail="Missing X-API-Key header")
    
    key_hash = hash_api_key(api_key)
    tenant = db.query(database.Tenant).filter(
        database.Tenant.api_key_hash == key_hash,
        database.Tenant.is_active == True,
    ).first()
    
    if not tenant:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return tenant


def get_tenant_from_jwt(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> database.Tenant:
    """Authenticate dashboard requests via JWT Bearer token."""
    if not credentials:
        raise HTTPException(status_code=401, detail="Missing authorization token")
    
    payload = decode_jwt(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    tenant = db.query(database.Tenant).filter(
        database.Tenant.id == payload.get("tenant_id"),
        database.Tenant.is_active == True,
    ).first()
    if not tenant:
        raise HTTPException(status_code=401, detail="Tenant not found")
    return tenant


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> database.TenantUser:
    """Get the current dashboard user from JWT."""
    if not credentials:
        raise HTTPException(status_code=401, detail="Missing authorization token")
    
    payload = decode_jwt(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    user = db.query(database.TenantUser).filter(
        database.TenantUser.id == payload.get("user_id"),
        database.TenantUser.is_active == True,
    ).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def require_admin(user: database.TenantUser = Depends(get_current_user)) -> database.TenantUser:
    """Require the current user to have admin role."""
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
