"""
SS-Automation API Server

Two-Layer Architecture (N13):
- n8n handles orchestration: triggers, routing, notifications
- Python handles logic: API calls, data processing, business logic

Run:
    uvicorn src.api.main:app --reload --port 8000

    # Or with explicit host:
    uvicorn src.api.main:app --host 0.0.0.0 --port 8000
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown."""
    logger.info("Starting SS-Automation API server")
    yield
    logger.info("Shutting down SS-Automation API server")


# Create FastAPI app
app = FastAPI(
    title="SS-Automation API",
    description="Two-Layer Architecture: Python logic layer for n8n orchestration",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware for n8n webhook calls
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # n8n can call from any origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# Import and mount routers
# =============================================================================

# Drive API (Google Drive + Sheets)
from src.drive.api import router as drive_router
app.include_router(drive_router)

# Secrets API (Doppler integration for n8n - N17)
from src.api.secrets import router as secrets_router
app.include_router(secrets_router)

# Pipeline Output API (WF-07 step output storage)
from src.pipeline.output_api import router as output_router
app.include_router(output_router)


# =============================================================================
# Root endpoints
# =============================================================================

@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "SS-Automation API",
        "version": "1.0.0",
        "architecture": "Two-Layer (n8n orchestration + Python logic)",
        "endpoints": {
            "/drive/archive": "POST - Archive client fulfillment to Google Drive",
            "/drive/health": "GET - Check Drive/Sheets API connectivity",
            "/drive/tracker/create": "POST - Create progress tracker spreadsheet",
            "/drive/tracker/append": "POST - Append row to tracker",
            "/output/store": "POST - Store step output",
            "/output/step/{step}/{client}": "GET - Retrieve step output",
            "/output/fulfillment/extract-brief": "POST - Step 1: Extract client brief from transcript",
            "/secrets/{name}": "GET - Fetch secret from Doppler (whitelist-based)",
            "/secrets/health": "GET - Check Doppler connectivity",
            "/health": "GET - Overall API health",
        }
    }


@app.get("/health")
async def health():
    """Overall API health check."""
    return {
        "status": "healthy",
        "service": "ss-automation-api",
    }


# =============================================================================
# Main entry point
# =============================================================================

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "0.0.0.0")

    logger.info(f"Starting server on {host}:{port}")
    uvicorn.run(app, host=host, port=port)
