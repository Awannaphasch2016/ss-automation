"""
SS-Automation Fulfillment Pipeline API Server

Provides REST API for:
- Full pipeline execution (transcript -> Meta Ads)
- Individual step generation and testing
- Google Drive workspace management
- Progress tracking via Google Sheets

Run:
    doppler run -- uvicorn src.api.main:app --reload --port 8000

    # Or with explicit host:
    doppler run -- uvicorn src.api.main:app --host 0.0.0.0 --port 8000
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
    description="Fulfillment Pipeline API: transcript -> landing page -> Meta Ads",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware for cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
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

# Dashboard API (Meta Ads performance insights)
from src.api.dashboard_router import router as dashboard_router
app.include_router(dashboard_router)


# =============================================================================
# Root endpoints
# =============================================================================

@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "SS-Automation API",
        "version": "1.0.0",
        "architecture": "Fulfillment Pipeline (transcript -> Meta Ads)",
        "endpoints": {
            "pipeline": {
                "/output/run-pipeline": "POST - Run complete 7-step pipeline",
            },
            "generation": {
                "/output/fulfillment/extract-brief": "POST - Step 1: Extract client brief",
                "/output/generate/copy": "POST - Step 2: Generate strategy package",
                "/output/generate/page-spec": "POST - Step 3: Create page specification",
                "/output/generate/campaigns": "POST - Step 4: Create campaign structures",
                "/output/generate/landing-page": "POST - Step 5: Generate landing page HTML",
                "/output/deploy/landing-page": "POST - Step 6: Deploy to Vercel",
                "/output/create-ads": "POST - Step 7: Create Meta Ads",
            },
            "storage": {
                "/output/store": "POST - Store step output",
                "/output/step/{step}/{client}": "GET - Retrieve step output",
                "/output/client/{client}": "GET - List client outputs",
            },
            "drive": {
                "/drive/archive": "POST - Archive client fulfillment to Google Drive",
                "/drive/health": "GET - Check Drive/Sheets API connectivity",
                "/drive/tracker/create": "POST - Create progress tracker spreadsheet",
                "/drive/tracker/append": "POST - Append row to tracker",
            },
            "dashboard": {
                "/dashboard/summary": "GET - Account KPIs + daily metrics",
                "/dashboard/campaigns": "GET - Campaign performance table",
            },
            "health": {
                "/health": "GET - Overall API health",
                "/secrets/health": "GET - Check Doppler connectivity",
            },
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
