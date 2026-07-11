import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from incident.infrastructure.db.models import ProviderConfig


class ProviderConfigRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_name(self, name: str) -> ProviderConfig | None:
        result = await self._session.execute(select(ProviderConfig).where(ProviderConfig.name == name))
        return result.scalar_one_or_none()

    async def list_enabled(self) -> list[ProviderConfig]:
        result = await self._session.execute(
            select(ProviderConfig).where(ProviderConfig.is_enabled.is_(True))
        )
        return list(result.scalars().all())

    async def create(
        self,
        name: str,
        provider_type: str,
        config: dict,
        is_enabled: bool = True,
    ) -> ProviderConfig:
        provider = ProviderConfig(
            name=name,
            provider_type=provider_type,
            config=config,
            is_enabled=is_enabled,
        )
        self._session.add(provider)
        await self._session.flush()
        return provider

    async def update(self, provider_id: uuid.UUID, **kwargs) -> ProviderConfig | None:
        result = await self._session.execute(select(ProviderConfig).where(ProviderConfig.id == provider_id))
        provider = result.scalar_one_or_none()
        if provider is None:
            return None
        for key, value in kwargs.items():
            if hasattr(provider, key):
                setattr(provider, key, value)
        await self._session.flush()
        return provider
