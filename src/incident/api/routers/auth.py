"""Authentication and user management."""

import uuid

import bcrypt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from incident.api.auth import create_access_token, verify_password
from incident.api.deps import get_db, require_role
from incident.application.audit_service import AuditService
from incident.config import get_settings
from incident.infrastructure.db.models import User, UserRole
from incident.infrastructure.db.repositories.provider_config_repository import ProviderConfigRepository

limiter = Limiter(key_func=get_remote_address)
router = APIRouter(prefix="/api/v1", tags=["auth"])


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    role: UserRole = UserRole.SRE
    bootstrap_token: str | None = None


class CreateUserRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    role: UserRole = UserRole.SRE


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: str
    email: str
    role: str


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


@router.post("/auth/token", response_model=TokenResponse)
@limiter.limit("10/minute")
async def login(request: Request, body: LoginRequest, session: AsyncSession = Depends(get_db)):
    result = await session.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=401, detail="Account disabled")
    token = create_access_token(str(user.id), user.role)
    return TokenResponse(access_token=token)


@router.post("/auth/register", response_model=UserResponse, status_code=201)
@limiter.limit("5/minute")
async def register(request: Request, body: RegisterRequest, session: AsyncSession = Depends(get_db)):
    settings = get_settings()

    count_result = await session.execute(select(func.count()).select_from(User))
    user_count = count_result.scalar() or 0

    if user_count == 0:
        role = UserRole.ADMIN
    elif (
        settings.bootstrap_token
        and body.bootstrap_token
        and body.bootstrap_token == settings.bootstrap_token
    ):
        role = body.role
    else:
        raise HTTPException(
            status_code=403,
            detail="Registration closed. Use bootstrap token or ask an admin to create your account.",
        )

    existing = await session.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        id=uuid.uuid4(),
        email=body.email,
        hashed_password=_hash_password(body.password),
        role=role,
        is_active=True,
    )
    session.add(user)
    await session.flush()
    audit = AuditService(session)
    await audit.log("user_registered", "user", str(user.id), user.id, {"email": user.email, "role": role.value})
    return UserResponse(id=str(user.id), email=user.email, role=user.role.value)


@router.post("/auth/users", response_model=UserResponse, status_code=201)
async def create_user(
    body: CreateUserRequest,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_role(UserRole.ADMIN)),
):
    existing = await session.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        id=uuid.uuid4(),
        email=body.email,
        hashed_password=_hash_password(body.password),
        role=body.role,
        is_active=True,
    )
    session.add(user)
    await session.flush()
    audit = AuditService(session)
    await audit.log(
        "user_created",
        "user",
        str(user.id),
        admin.id,
        {"email": user.email, "role": body.role.value},
    )
    return UserResponse(id=str(user.id), email=user.email, role=user.role.value)


providers_router = APIRouter(prefix="/api/v1/providers", tags=["providers"])


class ProviderConfigRequest(BaseModel):
    name: str
    provider_type: str
    config: dict = {}
    is_enabled: bool = True


@providers_router.get("")
async def list_providers(
    session: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.ADMIN)),
):
    repo = ProviderConfigRepository(session)
    providers = await repo.list_enabled()
    return [
        {"id": str(p.id), "name": p.name, "provider_type": p.provider_type, "is_enabled": p.is_enabled}
        for p in providers
    ]


@providers_router.post("", status_code=201)
async def create_provider(
    request: ProviderConfigRequest,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.ADMIN)),
):
    repo = ProviderConfigRepository(session)
    provider = await repo.create(request.name, request.provider_type, request.config, request.is_enabled)
    return {"id": str(provider.id), "name": provider.name}
