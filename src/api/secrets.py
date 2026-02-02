"""
Secrets API - Doppler Integration for n8n

Two-Layer Architecture (N13 + N17):
- Doppler is the single source of truth for all secrets
- Python reads from environment (Doppler injects via `doppler run`)
- n8n calls this endpoint to fetch secrets at runtime
- This maintains DRY: one secret store, accessible from both layers

Security:
- Whitelist of allowed secret names (no arbitrary access)
- Never log secret values
- Rate limiting recommended in production

Usage from n8n:
    HTTP Request Node:
    - URL: http://localhost:8000/secrets/N8N_API_KEY
    - Method: GET
    - Response: {"name": "N8N_API_KEY", "value": "..."}
"""

import logging
import os
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/secrets", tags=["secrets"])


# =============================================================================
# Configuration
# =============================================================================

# Whitelist of secrets that can be fetched via API
# Add new secrets here as needed - this is the security boundary
ALLOWED_SECRETS = frozenset([
    # n8n API access
    "N8N_API_KEY",
    "N8N_API_URL",

    # Google credentials (path only, not the JSON content)
    "GOOGLE_CREDENTIALS_PATH",

    # Meta API (for future use)
    "META_ACCESS_TOKEN",
    "META_AD_ACCOUNT_ID",

    # Vercel deployment
    "VERCEL_TOKEN",
    "VERCEL_ORG_ID",
    "VERCEL_PROJECT_ID",
])


# =============================================================================
# Response Models
# =============================================================================

class SecretResponse(BaseModel):
    """Response model for a single secret."""
    name: str
    value: str


class SecretListResponse(BaseModel):
    """Response model for listing available secrets."""
    allowed_secrets: list[str]
    note: str = "Values are not returned in list. Fetch individually via GET /secrets/{name}"


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    doppler_configured: bool
    available_secrets: int


# =============================================================================
# Endpoints
# =============================================================================

@router.get("/health", response_model=HealthResponse)
async def secrets_health():
    """
    Check if Doppler secrets are accessible.

    Returns:
        Health status including whether Doppler appears configured
    """
    # Check if running under Doppler (it sets DOPPLER_* env vars)
    doppler_configured = bool(os.getenv("DOPPLER_PROJECT") or os.getenv("DOPPLER_CONFIG"))

    # Count how many allowed secrets are actually set
    available_count = sum(1 for name in ALLOWED_SECRETS if os.getenv(name))

    return HealthResponse(
        status="healthy",
        doppler_configured=doppler_configured,
        available_secrets=available_count,
    )


@router.get("/", response_model=SecretListResponse)
async def list_allowed_secrets():
    """
    List secret names that can be fetched (values not included).

    This is for discovery - shows what secrets are available via this API.
    """
    return SecretListResponse(
        allowed_secrets=sorted(ALLOWED_SECRETS),
    )


@router.get("/{secret_name}", response_model=SecretResponse)
async def get_secret(secret_name: str):
    """
    Fetch a single secret value by name.

    Args:
        secret_name: Name of the secret to fetch (must be in whitelist)

    Returns:
        Secret name and value

    Raises:
        403: If secret name is not in whitelist
        404: If secret is not set in environment

    Example:
        GET /secrets/N8N_API_KEY
        Response: {"name": "N8N_API_KEY", "value": "eyJhbGci..."}
    """
    # Security: Only allow whitelisted secrets
    if secret_name not in ALLOWED_SECRETS:
        logger.warning(f"Attempted to fetch non-whitelisted secret: {secret_name}")
        raise HTTPException(
            status_code=403,
            detail=f"Secret '{secret_name}' is not in the allowed list. "
                   f"Allowed: {sorted(ALLOWED_SECRETS)}"
        )

    # Fetch from environment (Doppler injects these)
    value = os.getenv(secret_name)

    if value is None:
        logger.error(f"Secret '{secret_name}' is whitelisted but not set in environment")
        raise HTTPException(
            status_code=404,
            detail=f"Secret '{secret_name}' is not configured. "
                   f"Ensure Doppler has this secret and you're running with 'doppler run'."
        )

    # Log access (but never the value!)
    logger.info(f"Secret fetched: {secret_name}")

    return SecretResponse(name=secret_name, value=value)
