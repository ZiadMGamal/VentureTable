"""Auth module - JWT, demo user, dependency."""
import os
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional

from jose import jwt, JWTError
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.api.schemas import UserResponse, TokenResponse
from app.infrastructure.repositories.sqlite_repo import SQLiteRepository


SECRET_KEY = os.getenv("JWT_SECRET", secrets.token_urlsafe(32))
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_repo() -> SQLiteRepository:
    from main import get_repository
    return get_repository()


def verify_password(plain, hashed):
    if hashed.startswith("sha256$"):
        _, salt, stored = hashed.split("$", 2)
        return secrets.compare_digest(hashlib.sha256((plain + salt).encode()).hexdigest(), stored)
    return False


def get_password_hash(password):
    salt = secrets.token_hex(16)
    return f"sha256${salt}${hashlib.sha256((password + salt).encode()).hexdigest()}"


def create_access_token(data, expires_delta=None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None


async def get_current_user_id(token: str = Depends(oauth2_scheme)) -> str:
    payload = decode_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=401, detail="Invalid token", headers={"WWW-Authenticate": "Bearer"})
    return payload["sub"]


async def get_current_user(user_id: str = Depends(get_current_user_id), repo: SQLiteRepository = Depends(get_repo)):
    user = await repo.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    # user.id is already the string from DB, we just convert to int for frontend response model
    return UserResponse(id=int(user.id), email=user.email, role='OWNER', is_demo=user.is_demo)


async def ensure_demo_user(repo: SQLiteRepository):
    demo_email = "demo@venturetable.app"
    existing = await repo.get_user_by_email(demo_email)
    if not existing:
        password_hash = get_password_hash("demo123")
        await repo.create_user(demo_email, password_hash, is_demo=True)


def create_token_response(user: UserResponse) -> TokenResponse:
    access_token = create_access_token(data={"sub": str(user.id)})
    return TokenResponse(token=access_token, user=user)
