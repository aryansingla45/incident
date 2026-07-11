"""GitHub Deployments and Actions provider for deployment history."""

import logging
from datetime import datetime, timezone

import httpx

from incident.config import get_settings
from incident.infrastructure.providers.base import (
    DeploymentInfo,
    DeploymentProvider,
    DeploymentResult,
)

logger = logging.getLogger(__name__)


class GitHubDeploymentProvider(DeploymentProvider):
    """Fetch deployment history from GitHub Deployments API and Actions workflow runs."""

    def __init__(self, token: str | None = None, repo: str | None = None) -> None:
        settings = get_settings()
        self._token = token or settings.github_token
        self._repo = repo or settings.github_repo
        self._base_url = "https://api.github.com"

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    async def get_recent_deployments(
        self, service: str, start: datetime, end: datetime
    ) -> DeploymentResult:
        if not self._token or not self._repo:
            return DeploymentResult()

        deployments: list[DeploymentInfo] = []

        async with httpx.AsyncClient(timeout=30) as client:
            # GitHub Deployments API
            dep_response = await client.get(
                f"{self._base_url}/repos/{self._repo}/deployments",
                params={"per_page": 30},
                headers=self._headers(),
            )
            if dep_response.status_code == 200:
                for item in dep_response.json():
                    created = datetime.fromisoformat(
                        item["created_at"].replace("Z", "+00:00")
                    )
                    if created < start or created > end:
                        continue
                    env = item.get("environment", "unknown")
                    if service not in env and service not in item.get("description", ""):
                        continue

                    # Get deployment status for duration
                    status_resp = await client.get(
                        item["statuses_url"],
                        params={"per_page": 1},
                        headers=self._headers(),
                    )
                    duration = None
                    status = "unknown"
                    if status_resp.status_code == 200 and status_resp.json():
                        st = status_resp.json()[0]
                        status = st.get("state", "unknown")
                        if st.get("created_at"):
                            status_time = datetime.fromisoformat(
                                st["created_at"].replace("Z", "+00:00")
                            )
                            duration = int((status_time - created).total_seconds())

                    deployments.append(
                        DeploymentInfo(
                            service_name=service,
                            version=item.get("sha", "")[:8],
                            image=None,
                            deployed_at=created,
                            duration_seconds=duration,
                            status=status,
                            changed_services=[env],
                        )
                    )

            # GitHub Actions workflow runs (deploy workflows)
            runs_response = await client.get(
                f"{self._base_url}/repos/{self._repo}/actions/runs",
                params={"per_page": 20, "status": "completed"},
                headers=self._headers(),
            )
            if runs_response.status_code == 200:
                for run in runs_response.json().get("workflow_runs", []):
                    created = datetime.fromisoformat(
                        run["created_at"].replace("Z", "+00:00")
                    )
                    if created < start or created > end:
                        continue
                    name = run.get("name", "")
                    if "deploy" not in name.lower() and service not in name.lower():
                        continue

                    updated = datetime.fromisoformat(
                        run["updated_at"].replace("Z", "+00:00")
                    )
                    deployments.append(
                        DeploymentInfo(
                            service_name=service,
                            version=run.get("head_sha", "")[:8],
                            image=None,
                            deployed_at=created,
                            duration_seconds=int((updated - created).total_seconds()),
                            status=run.get("conclusion", "unknown"),
                            changed_services=[name],
                        )
                    )

        deployments.sort(key=lambda d: d.deployed_at, reverse=True)
        return DeploymentResult(deployments=deployments[:20])
