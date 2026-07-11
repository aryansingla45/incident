import httpx

from incident.config import get_settings
from incident.infrastructure.providers.base import TicketingProvider, TicketResult


def _strict_mode() -> bool:
    settings = get_settings()
    return settings.strict_integrations or settings.environment in ("production", "staging")


class JiraProvider(TicketingProvider):
    def __init__(
        self,
        url: str | None = None,
        token: str | None = None,
        project_key: str | None = None,
        email: str | None = None,
    ) -> None:
        settings = get_settings()
        self._url = (url or settings.jira_url).rstrip("/")
        self._token = token or settings.jira_api_token
        self._project = project_key or settings.jira_project_key
        self._email = email or settings.jira_user_email

    async def create_ticket(
        self, title: str, description: str, metadata: dict | None = None
    ) -> TicketResult:
        if not self._url or not self._token or self._token == "...":
            if _strict_mode():
                return TicketResult(
                    success=False,
                    error="Jira not configured (set JIRA_URL, JIRA_API_TOKEN, JIRA_USER_EMAIL)",
                )
            return TicketResult(success=True, ticket_key="INC-STUB", ticket_url="https://jira.example/INC-STUB")

        payload = {
            "fields": {
                "project": {"key": self._project},
                "summary": title,
                "description": description,
                "issuetype": {"name": "Incident"},
            }
        }
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self._url}/rest/api/3/issue",
                json=payload,
                auth=(self._email, self._token),
                headers={"Content-Type": "application/json"},
            )
            if response.status_code >= 400:
                return TicketResult(success=False, error=response.text)
            data = response.json()
            key = data.get("key", "")
            return TicketResult(success=True, ticket_key=key, ticket_url=f"{self._url}/browse/{key}")
