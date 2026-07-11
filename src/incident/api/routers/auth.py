from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from incident.api.auth import create_access_token, verify_password
from incident.api.deps import get_db, require_role
from incident.infrastructure.db.models import User, UserRole
from incident.infrastructure.db.repositories.provider_config_repository import ProviderConfigRepository

router = APIRouter(prefix="/api/v1", tags=["auth"])


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/auth/token", response_model=TokenResponse)
async def login(request: LoginRequest, session: AsyncSession = Depends(get_db)):
    result = await session.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(request.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token(str(user.id), user.role)
    return TokenResponse(access_token=token)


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
    return [{"id": str(p.id), "name": p.name, "provider_type": p.provider_type, "is_enabled": p.is_enabled} for p in providers]


@providers_router.post("", status_code=201)
async def create_provider(
    request: ProviderConfigRequest,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.ADMIN)),
):
    repo = ProviderConfigRepository(session)
    provider = await repo.create(request.name, request.provider_type, request.config, request.is_enabled)
    return {"id": str(provider.id), "name": provider.name}
