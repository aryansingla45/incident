from datetime import datetime

import httpx

from incident.config import get_settings
from incident.infrastructure.providers.base import CommitInfo, GitProvider, GitResult


class GitHubProvider(GitProvider):
    def __init__(self, token: str | None = None, repo: str | None = None) -> None:
        settings = get_settings()
        self._token = token or settings.github_token
        self._repo = repo or settings.github_repo
        self._base_url = "https://api.github.com"

    async def get_recent_changes(
        self, repo: str, start: datetime, end: datetime
    ) -> GitResult:
        repo = repo or self._repo
        if not repo or not self._token:
            return GitResult(summary="GitHub not configured")

        headers = {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/vnd.github+json",
        }
        since = start.isoformat()
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self._base_url}/repos/{repo}/commits",
                params={"since": since},
                headers=headers,
            )
            response.raise_for_status()
            data = response.json()

        commits = []
        for item in data[:20]:
            commit = item.get("commit", {})
            commits.append(
                CommitInfo(
                    sha=item.get("sha", ""),
                    message=commit.get("message", ""),
                    author=commit.get("author", {}).get("name", "unknown"),
                    timestamp=datetime.fromisoformat(
                        commit.get("author", {}).get("date", "").replace("Z", "+00:00")
                    ),
                )
            )
        return GitResult(
            commits=commits,
            summary=f"Found {len(commits)} commits since {since}",
        )
