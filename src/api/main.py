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

from src.middleware.api_key_auth import ApiKeyAuthMiddleware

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

    from sqlalchemy import text
    from sqlalchemy.orm import sessionmaker
    from src.multi_tenant.client_store import ClientStore
    from src.linkedin.models import create_db_engine, get_database_url

    # Initialize shared database engine + session factory
    try:
        db_url = get_database_url()
        db_engine = create_db_engine(database_url=db_url)
        app.state.db_session_factory = sessionmaker(bind=db_engine)
        logger.info("Database engine initialized")

        # ClientStore reuses same engine
        encryption_key = os.environ.get("CLIENT_SECRETS_ENCRYPTION_KEY", "")
        if encryption_key:
            app.state.client_store = ClientStore(
                engine=db_engine,
                encryption_key=encryption_key,
            )
            logger.info("ClientStore initialized for multi-tenant credentials")
        else:
            app.state.client_store = None
            logger.warning(
                "CLIENT_SECRETS_ENCRYPTION_KEY not set - multi-tenant disabled. "
                "Set it in Doppler to enable per-client credentials."
            )

        # Startup health: log how many active clients are configured
        try:
            with db_engine.connect() as conn:
                result = conn.execute(text("SELECT COUNT(*) FROM clients WHERE is_active = true"))
                client_count = result.scalar()
            logger.info(f"Startup health: {client_count} active client(s) in database")
        except Exception as e:
            logger.warning(f"Could not query client count: {e}")

    except Exception as e:
        app.state.db_session_factory = None
        app.state.client_store = None
        logger.warning(f"Failed to initialize database: {e}")

    # Start LinkedIn posting scheduler
    from src.linkedin.posting.scheduler import start_scheduler, stop_scheduler
    try:
        start_scheduler(session_factory=app.state.db_session_factory)
    except Exception as e:
        logger.warning(f"Failed to start posting scheduler: {e}")

    yield

    # Stop LinkedIn posting scheduler
    try:
        stop_scheduler()
    except Exception as e:
        logger.warning(f"Error stopping posting scheduler: {e}")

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

# API key auth for tunnel-exposed endpoints
app.add_middleware(ApiKeyAuthMiddleware)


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

# LinkedIn Posting API (content generation + scheduling)
from src.linkedin.posting.api import router as posting_router
app.include_router(posting_router)

# Cold Email API (sequence generation + ESP campaign management)
from src.cold_email.api import router as cold_email_router
app.include_router(cold_email_router)

# llms.txt - Machine-readable API reference for LLM agents
from src.api.llm_txt import router as llm_txt_router
app.include_router(llm_txt_router)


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
                "/api/dashboard/summary": "GET - Account KPIs + daily metrics",
                "/api/dashboard/campaigns": "GET - Campaign performance table",
            },
            "cold_email": {
                "/api/cold-email/create-campaign": "POST - Full flow: generate copy + create campaign + upload leads",
                "/api/cold-email/generate-copy": "POST - Generate email sequences only",
                "/api/cold-email/upload-leads": "POST - Add leads to existing campaign",
                "/api/cold-email/launch/{id}": "POST - Launch a draft campaign",
                "/api/cold-email/pause/{id}": "POST - Pause an active campaign",
                "/api/cold-email/status/{id}": "GET - Campaign status + analytics",
                "/api/cold-email/accounts": "GET - List connected email accounts",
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
