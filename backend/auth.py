import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

security = HTTPBearer()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def create_access_token(user_id: int, email: str) -> str:
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise HTTPException(
            status_code=503,
            detail={"error": "JWT_SECRET_MISSING", "message": "JWT_SECRET is not configured."},
        )
    payload = {
        "sub": str(user_id),
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise HTTPException(
            status_code=503,
            detail={"error": "JWT_SECRET_MISSING", "message": "JWT_SECRET is not configured."},
        )
    try:
        payload = jwt.decode(credentials.credentials, secret, algorithms=["HS256"])
        return {"id": int(payload["sub"]), "email": payload["email"]}
    except (jwt.PyJWTError, ValueError, KeyError):
        raise HTTPException(
            status_code=401,
            detail={"error": "INVALID_TOKEN", "message": "Invalid or expired token."},
        )
