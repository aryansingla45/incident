import json

from incident.infrastructure.llm.base import LLMProvider


class MockLLMProvider(LLMProvider):
    def __init__(self, responses: dict[str, str] | None = None) -> None:
        self._responses = responses or {}
        self.calls: list[dict] = []

    async def complete(self, prompt: str, system: str = "", json_mode: bool = False) -> str:
        self.calls.append({"prompt": prompt, "system": system})
        for key, value in self._responses.items():
            if key in prompt:
                return value
        if json_mode:
            return json.dumps({"summary": "mock analysis", "confidence": 0.75})
        return "Mock LLM response based on available evidence."

    async def complete_structured(self, prompt: str, system: str, schema: type) -> dict:
        result = await self.complete(prompt, system, json_mode=True)
        return json.loads(result)
