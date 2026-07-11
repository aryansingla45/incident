import httpx

from incident.config import get_settings
from incident.infrastructure.providers.base import NotificationProvider, NotificationResult


def _strict_mode() -> bool:
    settings = get_settings()
    return settings.strict_integrations or settings.environment in ("production", "staging")


class SlackProvider(NotificationProvider):
    def __init__(self, token: str | None = None, channel: str | None = None) -> None:
        settings = get_settings()
        self._token = token or settings.slack_bot_token
        self._channel = channel or settings.slack_channel

    async def send(self, channel: str, message: str, metadata: dict | None = None) -> NotificationResult:
        if not self._token or self._token == "xoxb-...":
            if _strict_mode():
                return NotificationResult(
                    success=False,
                    channel=channel,
                    error="Slack not configured (set SLACK_BOT_TOKEN)",
                )
            return NotificationResult(success=True, channel=channel, message_id="stub")

        target = channel if channel.startswith("#") or channel.startswith("C") else self._channel
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "https://slack.com/api/chat.postMessage",
                headers={"Authorization": f"Bearer {self._token}"},
                json={"channel": target, "text": message, "blocks": metadata.get("blocks") if metadata else None},
            )
            data = response.json()
            if not data.get("ok"):
                return NotificationResult(success=False, channel=target, error=data.get("error"))
            return NotificationResult(success=True, channel=target, message_id=data.get("ts"))
