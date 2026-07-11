import uuid
from collections.abc import AsyncGenerator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from incident.api.auth import TokenData, decode_token
from incident.config import get_settings
from incident.infrastructure.db.models import User, UserRole
from incident.infrastructure.db.session import async_session_factory
from incident.infrastructure.embeddings.base import EmbeddingProvider
from incident.infrastructure.llm.base import LLMProvider
from incident.infrastructure.providers.registry import ProviderRegistry, get_provider_registry

security = HTTPBearer(auto_error=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def get_providers() -> ProviderRegistry:
    return get_provider_registry()


def get_llm() -> LLMProvider:
    from incident.infrastructure.llm.mock_provider import MockLLMProvider

    settings = get_settings()
    if settings.openai_api_key and settings.openai_api_key != "sk-...":
        from incident.infrastructure.llm.openai_provider import OpenAILLMProvider
        return OpenAILLMProvider()
    return MockLLMProvider()


def get_embedder() -> EmbeddingProvider:
    from incident.infrastructure.embeddings.mock_embeddings import MockEmbeddingProvider

    settings = get_settings()
    if settings.openai_api_key and settings.openai_api_key != "sk-...":
        from incident.infrastructure.embeddings.openai_embeddings import OpenAIEmbeddingProvider
        return OpenAIEmbeddingProvider()
    return MockEmbeddingProvider()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    session: AsyncSession = Depends(get_db),
) -> User | None:
    if credentials is None:
        return None
    token_data = decode_token(credentials.credentials)
    if token_data is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    result = await session.execute(select(User).where(User.id == uuid.UUID(token_data.sub)))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def require_role(*roles: UserRole):
    async def checker(user: User = Depends(get_current_user)) -> User:
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
        if user.role not in roles and user.role != UserRole.ADMIN:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user

    return checker
