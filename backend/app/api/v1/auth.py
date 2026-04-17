"""Authentication API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, EmailStr

from app.core.exceptions import AuthenticationError
from app.dependencies import get_current_user, get_db, require_role
from app.models import User, UserRole
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["authentication"])


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: UserRole = UserRole.VIEWER


class RefreshRequest(BaseModel):
    refresh_token: str


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: UserRole
    is_active: bool

    model_config = {"from_attributes": True}


@router.post("/login", response_model=AuthResponse)
async def login(
    request: LoginRequest,
    db=Depends(get_db),
) -> AuthResponse:
    """Authenticate user and return tokens."""
    service = AuthService(db)
    user = await service.authenticate_user(request.email, request.password)
    tokens = service.create_tokens(user)
    return AuthResponse(**tokens)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    db=Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
) -> UserResponse:
    """Register a new user (admin only)."""
    service = AuthService(db)
    user = await service.register_user(
        email=request.email,
        password=request.password,
        full_name=request.full_name,
        role=request.role,
        created_by=current_user.id,
    )
    return UserResponse.model_validate(user)


@router.post("/refresh", response_model=AuthResponse)
async def refresh(
    request: RefreshRequest,
    db=Depends(get_db),
) -> AuthResponse:
    """Refresh access token using refresh token."""
    service = AuthService(db)
    user_id = service.verify_refresh(request.refresh_token)

    from sqlalchemy import select
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None or not user.is_active:
        raise AuthenticationError(detail="User not found or inactive")

    tokens = service.create_tokens(user)
    return AuthResponse(**tokens)


@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user),
) -> dict:
    """Logout current user (client should discard tokens)."""
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Get current user profile."""
    return UserResponse.model_validate(current_user)