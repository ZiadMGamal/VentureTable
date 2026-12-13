"""Auth router - register, login, demo."""
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.schemas import RegisterRequest, LoginRequest, TokenResponse, UserResponse
from app.api.auth import (
    verify_password, get_password_hash, create_token_response,
    get_current_user, ensure_demo_user
)
from app.infrastructure.repositories.sqlite_repo import SQLiteRepository
from app.api.auth import get_repo

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse)
async def register(request: RegisterRequest, repo: SQLiteRepository = Depends(get_repo)):
    existing = await repo.get_user_by_email(request.email)
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    password_hash = get_password_hash(request.password)
    user = await repo.create_user(request.email, password_hash, is_demo=False)
    user_resp = UserResponse(id=int(user.id) if str(user.id).isdigit() else 1, email=user.email, role=request.role or 'OWNER', is_demo=user.is_demo)
    return create_token_response(user_resp)


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, repo: SQLiteRepository = Depends(get_repo)):
    user = await repo.get_user_by_email(request.email)
    if not user or not verify_password(request.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password", headers={"WWW-Authenticate": "Bearer"})
    user_resp = UserResponse(id=int(user.id) if str(user.id).isdigit() else 1, email=user.email, role='OWNER', is_demo=user.is_demo)
    return create_token_response(user_resp)


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: UserResponse = Depends(get_current_user)):
    return current_user


@router.post("/demo-login", response_model=TokenResponse)
async def demo_login(repo: SQLiteRepository = Depends(get_repo)):
    await ensure_demo_user(repo)
    user = await repo.get_user_by_email("demo@venturetable.app")
    if not user:
        raise HTTPException(status_code=500, detail="Demo user not found")
    user_resp = UserResponse(id=int(user.id) if str(user.id).isdigit() else 1, email=user.email, role='OWNER', is_demo=True)
    return create_token_response(user_resp)
