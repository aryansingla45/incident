from sqlalchemy.ext.asyncio import AsyncSession

from incident.infrastructure.db.repositories.provider_config_repository import ProviderConfigRepository


class ProviderConfigService:
    def __init__(self, session: AsyncSession) -> None:
        self._repo = ProviderConfigRepository(session)

    async def list_enabled(self):
        return await self._repo.list_enabled()

    async def create(self, name: str, provider_type: str, config: dict, is_enabled: bool = True):
        return await self._repo.create(name, provider_type, config, is_enabled)
