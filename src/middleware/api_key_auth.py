"""
API Key Authentication Middleware

Validates X-API-Key header against TUNNEL_API_KEY env var.
Used to protect endpoints exposed via Cloudflare Tunnel.

Exempt paths:
- /health (uptime monitoring)
- /webhook/unipile (Unipile can't send custom headers; validated by handler)
"""

import os

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

# Paths that don't require API key authentication
EXEMPT_PATHS = {"/health", "/webhook/unipile", "/llms.txt", "/llms-full.txt"}


class ApiKeyAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Let CORS preflight requests through — CORSMiddleware handles them
        if request.method == "OPTIONS":
            return await call_next(request)

        # Skip auth for exempt paths
        if request.url.path in EXEMPT_PATHS:
            return await call_next(request)

        expected_key = os.environ.get("TUNNEL_API_KEY", "")
        if not expected_key:
            # No key configured — reject all non-exempt requests
            return JSONResponse(
                status_code=401,
                content={"detail": "API key not configured on server"},
            )

        provided_key = request.headers.get("X-API-Key", "")
        if provided_key != expected_key:
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid or missing API key"},
            )

        return await call_next(request)
