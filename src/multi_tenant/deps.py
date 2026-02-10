"""
FastAPI Dependencies for Multi-Tenant Client Resolution

Resolves client_id from the request body and fetches credentials from Supabase.

Usage in endpoints:
    @router.post("/some-endpoint")
    async def endpoint(
        creds: ClientCredentials = Depends(get_client_credentials),
    ):
        client = build_drive_client(creds)
        ...
"""

import logging

from fastapi import HTTPException, Request

from src.multi_tenant.models import ClientCredentials

logger = logging.getLogger(__name__)


async def get_client_credentials(request: Request) -> ClientCredentials:
    """
    Extract client_id from request body and resolve credentials from Supabase.

    The ClientStore must be wired into app.state.client_store during lifespan.

    Returns:
        ClientCredentials with all decrypted fields

    Raises:
        HTTPException 400: If client_id is missing from request body
        HTTPException 404: If client_id not found or inactive
        HTTPException 500: If ClientStore not initialized
    """
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Request body must be valid JSON")

    client_id = body.get("client_id")
    if not client_id:
        raise HTTPException(status_code=400, detail="client_id is required in request body")

    client_store = getattr(request.app.state, "client_store", None)
    if client_store is None:
        raise HTTPException(
            status_code=500,
            detail="ClientStore not initialized. Check server startup logs.",
        )

    try:
        return client_store.get_credentials(client_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
