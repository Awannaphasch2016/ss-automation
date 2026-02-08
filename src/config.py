"""
Application Configuration

Single entry point for all environment variables.
Load .env files and validate required configuration at startup.

Pattern: python-env skill (.claude/skills/python-env/SKILL.md)
- Single load point (not scattered)
- Validate at startup (fail fast)
- Type-safe conversions
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# =============================================================================
# Determine paths
# =============================================================================

# Project root (parent of src/)
PROJECT_ROOT = Path(__file__).parent.parent

# =============================================================================
# Load environment variables
# =============================================================================

# Load in order (later overrides earlier with override=True)
load_dotenv(PROJECT_ROOT / '.env')
load_dotenv(PROJECT_ROOT / '.env.local', override=True)

# =============================================================================
# Required configuration (fail fast if missing)
# =============================================================================

# Google Sheets - path to credentials file
GOOGLE_CREDENTIALS_PATH = PROJECT_ROOT / os.environ.get(
    'GOOGLE_CREDENTIALS_PATH',
    'credentials.json'
)

# Google Sheets - name of sheet to write to
SHEET_NAME = os.environ.get('SHEET_NAME', 'Ad Metrics Dashboard')

# =============================================================================
# Optional configuration (with defaults)
# =============================================================================

# Meta Graph API
META_ACCESS_TOKEN = os.environ.get('META_ACCESS_TOKEN', '')
META_AD_ACCOUNT_ID = os.environ.get('META_AD_ACCOUNT_ID', '')
META_DATE_PRESET = os.environ.get('META_DATE_PRESET', 'yesterday')

# Application settings
DEBUG = os.environ.get('DEBUG', 'false').lower() in ('true', '1', 'yes')
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO').upper()

# =============================================================================
# LinkedIn Automation (Unipile)
# =============================================================================

# Unipile API for LinkedIn messaging
# Get your DSN from Unipile Dashboard (top right): https://dashboard.unipile.com/
# Format: api1.unipile.com:PORT (port varies per account, e.g., 13111, 13211)
UNIPILE_API_KEY = os.environ.get('UNIPILE_API_KEY', '')
UNIPILE_DSN = os.environ.get('UNIPILE_DSN', 'api1.unipile.com:13111')

# =============================================================================
# LinkedIn Automation (HeyReach) - Alternative to Unipile
# =============================================================================

# HeyReach API for LinkedIn messaging
# Get API key from: HeyReach Dashboard > Integrations > n8n > Generate API Key
# Note: The "n8n API Key" is the general API key, works for any integration
HEYREACH_API_KEY = os.environ.get('HEYREACH_API_KEY', '')
HEYREACH_API_URL = os.environ.get('HEYREACH_API_URL', 'https://api.heyreach.io/api/public')

# OpenRouter API for LLM responses (supports Claude, GPT, etc.)
OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY', '')
OPENROUTER_MODEL = os.environ.get('OPENROUTER_MODEL', 'anthropic/claude-sonnet-4')

# LinkedIn automation settings
LINKEDIN_MAX_DAILY_RESPONSES = int(os.environ.get('LINKEDIN_MAX_DAILY_RESPONSES', '50'))
LINKEDIN_MIN_DELAY_SECONDS = int(os.environ.get('LINKEDIN_MIN_DELAY_SECONDS', '30'))
LINKEDIN_MAX_DELAY_SECONDS = int(os.environ.get('LINKEDIN_MAX_DELAY_SECONDS', '120'))
LINKEDIN_SYSTEM_PROMPT = os.environ.get('LINKEDIN_SYSTEM_PROMPT', '''
You are a professional assistant responding to LinkedIn messages.
Be helpful, concise, and professional. Keep responses under 200 words.
Do not be pushy or salesy. Focus on providing value.
If you don't know something, say so honestly.
'''.strip())

# =============================================================================
# Slack Integration (Human Review for LinkedIn Automation)
# =============================================================================

# Slack webhook URL for sending draft reviews
# Get from: Slack > Apps > Incoming Webhooks > Add New Webhook to Workspace
SLACK_WEBHOOK_URL = os.environ.get('SLACK_WEBHOOK_URL', '')

# Slack channel ID for draft reviews (optional - webhook determines channel)
SLACK_CHANNEL_ID = os.environ.get('SLACK_CHANNEL_ID', '')

# Check if Slack review is configured
SLACK_REVIEW_CONFIGURED = bool(SLACK_WEBHOOK_URL)

# =============================================================================
# HubSpot CRM Integration
# =============================================================================

# HubSpot private app access token
# Get from: Settings > Integrations > Private Apps > Create private app
# Required scopes: crm.objects.deals.read, crm.objects.contacts.read,
#                  crm.objects.companies.read, crm.objects.owners.read
HUBSPOT_ACCESS_TOKEN = os.environ.get('HUBSPOT_ACCESS_TOKEN', '')

# Check if HubSpot is configured
HUBSPOT_CONFIGURED = bool(HUBSPOT_ACCESS_TOKEN)

# =============================================================================
# ClickUp PM Tool Integration
# =============================================================================

# ClickUp personal API token
# Get from: ClickUp > Settings > Apps > API Token
CLICKUP_API_TOKEN = os.environ.get('CLICKUP_API_TOKEN', '')

# Default workspace and space IDs (set these after first run)
CLICKUP_WORKSPACE_ID = os.environ.get('CLICKUP_WORKSPACE_ID', '')
CLICKUP_SPACE_ID = os.environ.get('CLICKUP_SPACE_ID', '')

# Check if ClickUp is configured
CLICKUP_CONFIGURED = bool(CLICKUP_API_TOKEN)

# =============================================================================
# Google Drive Integration (Service Account)
# =============================================================================

# Service account credentials JSON (stored as string in Doppler)
# Get from: Google Cloud Console > IAM > Service Accounts > Keys > Add Key
GOOGLE_SERVICE_ACCOUNT_JSON = os.environ.get('GOOGLE_SERVICE_ACCOUNT_JSON', '')

# Parent folder ID where client folders will be created
# Get from: Open folder in Drive > URL contains /folders/<ID>
# IMPORTANT: Share this folder with service account email (Editor access)
GOOGLE_DRIVE_PARENT_FOLDER_ID = os.environ.get('GOOGLE_DRIVE_PARENT_FOLDER_ID', '')

# Check if Google Drive is configured
GOOGLE_DRIVE_CONFIGURED = bool(GOOGLE_SERVICE_ACCOUNT_JSON and GOOGLE_DRIVE_PARENT_FOLDER_ID)

# =============================================================================
# Scheduling / Booking Integration
# =============================================================================

# Calendly booking link for onboarding calls
# Get from: Calendly > Event Types > Share > Copy Link
# Example: https://calendly.com/your-name/onboarding-call
CALENDLY_BOOKING_URL = os.environ.get('CALENDLY_BOOKING_URL', '')

# Default days until onboarding call due date
ONBOARDING_DUE_DAYS = int(os.environ.get('ONBOARDING_DUE_DAYS', '3'))

# =============================================================================
# Transcription (Groq Whisper)
# =============================================================================

# Groq API key for Whisper transcription
# Get from: https://console.groq.com/ (free)
GROQ_API_KEY = os.environ.get('GROQ_API_KEY', '')

# Check if transcription is configured
TRANSCRIPTION_CONFIGURED = bool(GROQ_API_KEY)

# =============================================================================
# OpenAI API (DALL-E 3 for Image Generation)
# =============================================================================

# OpenAI API key for DALL-E 3
# Get from: https://platform.openai.com/api-keys
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', '')

# =============================================================================
# Pollinations.ai (Free Image Generation for Testing)
# =============================================================================

# Pollinations API token (completely optional - works without it!)
# Get from: https://pollinations.ai/ (completely free, unlimited)
# Note: Pollinations.ai does NOT require authentication for basic usage
#       Token only needed for advanced features (if they add them in future)
POLLINATION_API_TOKEN = os.environ.get('POLLINATION_API_TOKEN', '')

# Image generation provider: 'openai' or 'pollinations'
# Default to pollinations (free) if OpenAI key not set
IMAGE_GENERATION_PROVIDER = os.environ.get(
    'IMAGE_GENERATION_PROVIDER',
    'openai' if OPENAI_API_KEY else 'pollinations'
)

# Check if image generation is configured
# Pollinations is ALWAYS available (no auth required)
# OpenAI requires API key
OPENAI_CONFIGURED = bool(OPENAI_API_KEY)
POLLINATIONS_CONFIGURED = True  # Always available - no auth required!
IMAGE_GENERATION_CONFIGURED = OPENAI_CONFIGURED or POLLINATIONS_CONFIGURED

# =============================================================================
# Serper.dev Web Search API (for Lead Enrichment)
# =============================================================================

# Serper.dev API key for Google search results
# Get from: https://serper.dev/ (2,500 free searches, then $50/50k)
# Used for: Lead enrichment, company lookups, web search
SERPER_API_KEY = os.environ.get('SERPER_API', '')

# Serper API URL
SERPER_API_URL = os.environ.get('SERPER_API_URL', 'https://google.serper.dev')

# Check if Serper is configured
SERPER_CONFIGURED = bool(SERPER_API_KEY)

# =============================================================================
# Impressum Scraper
# =============================================================================

# Enable/disable impressum scraping functionality
IMPRESSUM_SCRAPER_ENABLED = os.environ.get('IMPRESSUM_SCRAPER_ENABLED', 'true').lower() in ('true', '1', 'yes')

# Google Sheets output for impressum data
IMPRESSUM_OUTPUT_SHEET_NAME = os.environ.get('IMPRESSUM_OUTPUT_SHEET_NAME', 'Impressum Data')

# Scraper settings
IMPRESSUM_MAX_RETRIES = int(os.environ.get('IMPRESSUM_MAX_RETRIES', '3'))
IMPRESSUM_REQUEST_TIMEOUT = int(os.environ.get('IMPRESSUM_REQUEST_TIMEOUT', '10'))
IMPRESSUM_DELAY_BETWEEN_REQUESTS = float(os.environ.get('IMPRESSUM_DELAY_BETWEEN_REQUESTS', '1.0'))

# Check if impressum scraper is configured
IMPRESSUM_SCRAPER_CONFIGURED = IMPRESSUM_SCRAPER_ENABLED

# =============================================================================
# Vercel Deployment
# =============================================================================

# Vercel API token for deploying landing pages
# Get from: https://vercel.com/account/tokens
VERCEL_TOKEN = os.environ.get('VERCEL_TOKEN', '')

# Optional: Vercel team ID (for team deployments)
VERCEL_TEAM_ID = os.environ.get('VERCEL_TEAM_ID', '')

# Check if Vercel is configured
VERCEL_CONFIGURED = bool(VERCEL_TOKEN)

# =============================================================================
# Google Ads API
# =============================================================================

# Google Ads developer token (from Google Ads API Center)
# Get from: Google Ads > Tools & Settings > API Center > Developer token
GOOGLE_ADS_DEVELOPER_TOKEN = os.environ.get('GOOGLE_ADS_DEVELOPER_TOKEN', '')

# Google Ads customer ID (10-digit account number, no dashes)
# Get from: Google Ads account > top-right corner
GOOGLE_ADS_CUSTOMER_ID = os.environ.get('GOOGLE_ADS_CUSTOMER_ID', '')

# OAuth credentials reused from GOOGLE_OAUTH_TOKEN (already in Doppler)
GOOGLE_ADS_CONFIGURED = bool(
    GOOGLE_ADS_DEVELOPER_TOKEN
    and GOOGLE_ADS_CUSTOMER_ID
    and os.environ.get('GOOGLE_OAUTH_TOKEN', '')
)

# =============================================================================
# Cold Email (Instantly.ai)
# =============================================================================

# Instantly.ai API key for cold email campaigns
# Get from: https://app.instantly.ai/app/settings/integrations
INSTANTLY_API_KEY = os.environ.get('INSTANTLY_API_KEY', '')
INSTANTLY_API_URL = os.environ.get('INSTANTLY_API_URL', 'https://api.instantly.ai/api/v2')

# Check if Instantly is configured
INSTANTLY_CONFIGURED = bool(INSTANTLY_API_KEY)

# =============================================================================
# Tunnel / Remote Access
# =============================================================================

# API key for authenticating requests through Cloudflare Tunnel
# Generate with: doppler secrets set TUNNEL_API_KEY "$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
TUNNEL_API_KEY = os.environ.get('TUNNEL_API_KEY', '')

# =============================================================================
# Derived configuration
# =============================================================================

# Check if Meta API is configured (has access token)
META_API_CONFIGURED = bool(META_ACCESS_TOKEN and META_AD_ACCOUNT_ID)

# Check if LinkedIn automation is configured (either Unipile or HeyReach)
LINKEDIN_CONFIGURED = bool((UNIPILE_API_KEY or HEYREACH_API_KEY) and OPENROUTER_API_KEY)

# Check which LinkedIn provider is configured
HEYREACH_CONFIGURED = bool(HEYREACH_API_KEY and OPENROUTER_API_KEY)
UNIPILE_CONFIGURED = bool(UNIPILE_API_KEY and OPENROUTER_API_KEY)

# Use mock data if Meta API not configured
USE_MOCK_DATA = not META_API_CONFIGURED

# Mock data file path
MOCK_DATA_PATH = PROJECT_ROOT / 'mock_meta_api_data.json'

# =============================================================================
# Validation
# =============================================================================

def validate_config() -> list[str]:
    """
    Validate configuration at startup.

    Returns:
        List of warning messages (empty if all OK)

    Raises:
        ValueError: If critical configuration is missing
    """
    warnings = []
    errors = []

    # Check Google credentials file
    if not GOOGLE_CREDENTIALS_PATH.exists():
        errors.append(
            f"Google credentials file not found: {GOOGLE_CREDENTIALS_PATH}\n"
            f"  Run: python setup_wizard.py\n"
            f"  Or see: docs/GOOGLE_SETUP.md"
        )

    # Check sheet name
    if not SHEET_NAME:
        errors.append("SHEET_NAME is required but empty")

    # Warn if using mock data
    if USE_MOCK_DATA:
        warnings.append(
            "Meta API not configured - using mock data.\n"
            "  Set META_ACCESS_TOKEN and META_AD_ACCOUNT_ID in .env for live data."
        )

    # Check mock data exists if we're using it
    if USE_MOCK_DATA and not MOCK_DATA_PATH.exists():
        errors.append(
            f"Mock data file not found: {MOCK_DATA_PATH}\n"
            f"  Either configure Meta API or create mock data file."
        )

    # Raise if critical errors
    if errors:
        error_msg = "\n\nConfiguration errors:\n" + "\n".join(f"  - {e}" for e in errors)
        error_msg += "\n\nCopy .env.example to .env and configure:\n  cp .env.example .env"
        raise ValueError(error_msg)

    return warnings


def print_config_summary():
    """Print configuration summary for debugging."""
    print("=" * 60)
    print("CONFIGURATION SUMMARY")
    print("=" * 60)
    print(f"Project root: {PROJECT_ROOT}")
    print(f"Google credentials: {GOOGLE_CREDENTIALS_PATH}")
    print(f"  Exists: {GOOGLE_CREDENTIALS_PATH.exists()}")
    print(f"Sheet name: {SHEET_NAME}")
    print(f"Meta API configured: {META_API_CONFIGURED}")
    print(f"Using mock data: {USE_MOCK_DATA}")
    print(f"Debug mode: {DEBUG}")
    print(f"Log level: {LOG_LEVEL}")
    print("=" * 60)


# =============================================================================
# Auto-validate on import (fail fast)
# =============================================================================

# Only validate if not in test mode
if os.environ.get('TESTING', 'false').lower() != 'true':
    try:
        _warnings = validate_config()
        for warning in _warnings:
            print(f"⚠️  WARNING: {warning}")
    except ValueError as e:
        # Don't crash on import - let the application decide how to handle
        # But print the error so it's visible
        print(f"❌ CONFIG ERROR: {e}")
        # Re-raise so application can catch it
        raise
