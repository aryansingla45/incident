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
            if "remediation" in prompt.lower() or "resolution" in prompt.lower():
                return json.dumps({
                    "resolutions": [{
                        "action": "Rollback deployment to previous version",
                        "why": "Recent deploy likely caused regression",
                        "expected_impact": "Error rate should return to baseline",
                        "risks": "Brief downtime during rollback",
                        "priority": 1,
                    }],
                })
            return json.dumps({
                "causes": [{
                    "description": "Recent deployment introduced regression",
                    "confidence": 0.82,
                    "reasoning": "Error rate spike correlates with deploy",
                    "affected_services": ["api"],
                }],
            })
        return "Mock LLM response based on available evidence."

    async def complete_structured(self, prompt: str, system: str, schema: type) -> dict:
        result = await self.complete(prompt, system, json_mode=True)
        return json.loads(result)
