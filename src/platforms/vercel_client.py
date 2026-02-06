"""
Vercel Deployment Client

Deploy static HTML landing pages to Vercel using their API.

Required Doppler secret:
- VERCEL_TOKEN: API token from https://vercel.com/account/tokens

Usage:
    from src.platforms.vercel_client import VercelClient

    client = VercelClient()
    result = client.deploy_html(
        project_name="greenleaf-landscaping",
        html_content="<html>...</html>",
    )
    print(result["url"])  # https://greenleaf-landscaping-xxx.vercel.app
"""

import base64
import hashlib
import json
import logging
import re
from dataclasses import dataclass
from typing import Optional

import requests

from src.config import VERCEL_TOKEN, VERCEL_TEAM_ID

logger = logging.getLogger(__name__)


@dataclass
class DeploymentResult:
    """Result of a Vercel deployment."""
    success: bool
    url: Optional[str] = None
    deployment_id: Optional[str] = None
    project_name: Optional[str] = None
    error: Optional[str] = None
    mode: str = "live"

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "url": self.url,
            "deployment_id": self.deployment_id,
            "project_name": self.project_name,
            "error": self.error,
            "mode": self.mode,
        }


class VercelClient:
    """Client for deploying to Vercel."""

    API_BASE = "https://api.vercel.com"

    def __init__(self, token: str = None, team_id: str = None):
        self.token = token or VERCEL_TOKEN
        self.team_id = team_id or VERCEL_TEAM_ID

    def is_configured(self) -> bool:
        """Check if Vercel credentials are configured."""
        return bool(self.token)

    @property
    def _headers(self) -> dict:
        """Get API headers."""
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    def _get_team_param(self) -> str:
        """Get team query parameter if team ID is set."""
        return f"?teamId={self.team_id}" if self.team_id else ""

    def _sanitize_project_name(self, name: str) -> str:
        """Sanitize project name for Vercel (lowercase, alphanumeric, hyphens only)."""
        # Convert to lowercase
        name = name.lower()
        # Replace spaces and underscores with hyphens
        name = re.sub(r'[\s_]+', '-', name)
        # Remove any non-alphanumeric characters except hyphens
        name = re.sub(r'[^a-z0-9-]', '', name)
        # Remove consecutive hyphens
        name = re.sub(r'-+', '-', name)
        # Remove leading/trailing hyphens
        name = name.strip('-')
        # Limit length (Vercel max is 100)
        return name[:100]

    def _compute_file_sha(self, content: str) -> str:
        """Compute SHA1 hash for file content."""
        return hashlib.sha1(content.encode('utf-8')).hexdigest()

    def deploy_html(
        self,
        project_name: str,
        html_content: str,
        production: bool = True,
    ) -> DeploymentResult:
        """
        Deploy HTML content to Vercel.

        Args:
            project_name: Name for the Vercel project
            html_content: HTML content to deploy
            production: Whether to deploy to production (True) or preview

        Returns:
            DeploymentResult with URL and status
        """
        if not self.is_configured():
            logger.warning("Vercel not configured - returning mock deployment")
            slug = self._sanitize_project_name(project_name)
            return DeploymentResult(
                success=False,
                url=f"https://{slug}.vercel.app",
                error="VERCEL_TOKEN not configured. Set it in Doppler.",
                mode="mock",
            )

        project_name = self._sanitize_project_name(project_name)
        logger.info(f"Deploying to Vercel: {project_name}")

        try:
            # Step 1: Upload file to Vercel's blob storage
            file_sha = self._compute_file_sha(html_content)
            file_size = len(html_content.encode('utf-8'))

            upload_url = f"{self.API_BASE}/v2/files{self._get_team_param()}"
            upload_headers = {
                **self._headers,
                "x-vercel-digest": file_sha,
                "Content-Length": str(file_size),
                "Content-Type": "text/html",
            }

            upload_response = requests.post(
                upload_url,
                headers=upload_headers,
                data=html_content.encode('utf-8'),
                timeout=60,
            )

            # 200 = uploaded, 409 = already exists (both are fine)
            if upload_response.status_code not in (200, 409):
                logger.error(f"File upload failed: {upload_response.status_code} - {upload_response.text}")
                return DeploymentResult(
                    success=False,
                    error=f"File upload failed: {upload_response.status_code}",
                    mode="live",
                )

            logger.debug(f"File uploaded with SHA: {file_sha}")

            # Step 2: Create deployment with the file
            deploy_url = f"{self.API_BASE}/v13/deployments{self._get_team_param()}"

            deploy_payload = {
                "name": project_name,
                "files": [
                    {
                        "file": "index.html",
                        "sha": file_sha,
                        "size": file_size,
                    }
                ],
                "projectSettings": {
                    "framework": None,  # Static HTML
                },
                "target": "production" if production else "preview",
            }

            deploy_response = requests.post(
                deploy_url,
                headers=self._headers,
                json=deploy_payload,
                timeout=120,
            )

            if deploy_response.status_code not in (200, 201):
                logger.error(f"Deployment failed: {deploy_response.status_code} - {deploy_response.text}")
                return DeploymentResult(
                    success=False,
                    error=f"Deployment failed: {deploy_response.status_code} - {deploy_response.text[:200]}",
                    mode="live",
                )

            deploy_data = deploy_response.json()
            deployment_url = f"https://{deploy_data.get('url', project_name + '.vercel.app')}"
            deployment_id = deploy_data.get('id', '')

            logger.info(f"Deployed successfully: {deployment_url}")

            return DeploymentResult(
                success=True,
                url=deployment_url,
                deployment_id=deployment_id,
                project_name=project_name,
                mode="live",
            )

        except requests.RequestException as e:
            logger.error(f"Vercel API request failed: {e}")
            return DeploymentResult(
                success=False,
                error=f"API request failed: {str(e)}",
                mode="live",
            )
        except Exception as e:
            logger.error(f"Deployment failed unexpectedly: {e}")
            return DeploymentResult(
                success=False,
                error=f"Unexpected error: {str(e)}",
                mode="live",
            )

    def get_deployment_status(self, deployment_id: str) -> dict:
        """
        Get the status of a deployment.

        Args:
            deployment_id: The deployment ID from deploy_html()

        Returns:
            Deployment status dict
        """
        if not self.is_configured():
            return {"error": "VERCEL_TOKEN not configured", "state": "unknown"}

        url = f"{self.API_BASE}/v13/deployments/{deployment_id}{self._get_team_param()}"

        try:
            response = requests.get(url, headers=self._headers, timeout=30)
            if response.status_code == 200:
                data = response.json()
                return {
                    "id": data.get("id"),
                    "url": f"https://{data.get('url', '')}",
                    "state": data.get("readyState", "unknown"),
                    "created_at": data.get("createdAt"),
                }
            else:
                return {"error": f"API error: {response.status_code}", "state": "error"}
        except Exception as e:
            return {"error": str(e), "state": "error"}

    def list_deployments(self, project_name: str = None, limit: int = 10) -> list:
        """
        List recent deployments.

        Args:
            project_name: Optional project name to filter by
            limit: Maximum number of deployments to return

        Returns:
            List of deployment dicts
        """
        if not self.is_configured():
            return []

        params = f"limit={limit}"
        if project_name:
            params += f"&projectId={self._sanitize_project_name(project_name)}"
        if self.team_id:
            params += f"&teamId={self.team_id}"

        url = f"{self.API_BASE}/v6/deployments?{params}"

        try:
            response = requests.get(url, headers=self._headers, timeout=30)
            if response.status_code == 200:
                data = response.json()
                return [
                    {
                        "id": d.get("uid"),
                        "url": f"https://{d.get('url', '')}",
                        "state": d.get("state"),
                        "created_at": d.get("created"),
                        "name": d.get("name"),
                    }
                    for d in data.get("deployments", [])
                ]
            else:
                logger.error(f"Failed to list deployments: {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"Failed to list deployments: {e}")
            return []

    def health_check(self) -> dict:
        """
        Check if Vercel API is accessible.

        Returns:
            Health check result
        """
        result = {
            "platform": "vercel",
            "configured": self.is_configured(),
            "team_id": self.team_id or None,
        }

        if not self.is_configured():
            result["status"] = "not_configured"
            result["message"] = "Set VERCEL_TOKEN in Doppler"
            return result

        # Try to list deployments to verify token works
        try:
            url = f"{self.API_BASE}/v6/deployments?limit=1{self._get_team_param()}"
            response = requests.get(url, headers=self._headers, timeout=10)

            if response.status_code == 200:
                result["status"] = "healthy"
                result["message"] = "API accessible"
            elif response.status_code == 401:
                result["status"] = "unauthorized"
                result["message"] = "Invalid VERCEL_TOKEN"
            else:
                result["status"] = "error"
                result["message"] = f"API returned {response.status_code}"
        except Exception as e:
            result["status"] = "error"
            result["message"] = str(e)

        return result


# Convenience function
def deploy_to_vercel(
    project_name: str,
    html_content: str,
    production: bool = True,
) -> DeploymentResult:
    """
    Deploy HTML to Vercel (convenience function).

    Args:
        project_name: Name for the project
        html_content: HTML content to deploy
        production: Deploy to production (True) or preview

    Returns:
        DeploymentResult
    """
    client = VercelClient()
    return client.deploy_html(project_name, html_content, production)


if __name__ == "__main__":
    # Quick health check
    import json
    logging.basicConfig(level=logging.INFO)
    client = VercelClient()
    print(json.dumps(client.health_check(), indent=2))
