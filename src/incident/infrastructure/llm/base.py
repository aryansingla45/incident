from abc import ABC, abstractmethod


class LLMProvider(ABC):
    @abstractmethod
    async def complete(self, prompt: str, system: str = "", json_mode: bool = False) -> str:
        pass

    @abstractmethod
    async def complete_structured(self, prompt: str, system: str, schema: type) -> dict:
        pass
