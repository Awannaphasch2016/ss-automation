"""
llms.txt endpoint - Machine-readable API reference for LLM agents.

Implements the llms.txt specification (https://llmstxt.org/):
- GET /llms.txt      - Index with endpoint summaries
- GET /llms-full.txt - Full reference with params, types, and curl examples

Both endpoints are public (no API key required).
"""

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

router = APIRouter()

LLMS_TXT = """\
# SS-Automation API

> Fulfillment pipeline API that transforms client interview transcripts into
> deployed landing pages, Meta Ads campaigns, and Google Ads campaigns.
> Multi-tenant: pass client_id to resolve per-client credentials from Supabase.

Base URL: https://ss-automation-production.up.railway.app
Auth: X-API-Key header required on all endpoints except /health, /llms.txt, /llms-full.txt

## Pipeline

- [Run Full Pipeline](/output/run-pipeline): POST - Execute all 8 steps from transcript to deployed ads
- [Extract Brief](/output/fulfillment/extract-brief): POST - Step 1: Extract structured brief from transcript
- [Generate Strategy](/output/generate/copy): POST - Step 2: Generate messaging + ad copy package
- [Create Page Spec](/output/generate/page-spec): POST - Step 3: Create landing page specification
- [Create Campaigns](/output/generate/campaigns): POST - Step 4: Generate Meta + Google campaign structures
- [Generate Landing Page](/output/generate/landing-page): POST - Step 5: Generate HTML landing page
- [Deploy Landing Page](/output/deploy/landing-page): POST - Step 6: Deploy HTML to Vercel
- [Create Meta Ads](/output/create-ads): POST - Step 7: Create Meta Ads campaign via API
- [Create Google Ads](/output/create-google-ads): POST - Step 8: Create Google Ads from pipeline data

## Output Storage

- [Store Output](/output/store): POST - Store a pipeline step's output data
- [Get Step Output](/output/step/{step}/{client_name}): GET - Retrieve output for a specific step
- [List Client Outputs](/output/client/{client_name}): GET - List all outputs for a client
- [Job Status](/output/job-status): GET - Check async job status

## Google Drive

- [Drive Health](/drive/health): POST - Check Drive/Sheets connectivity for a client
- [Archive Fulfillment](/drive/archive): POST - Create client workspace in Google Drive
- [Create Tracker](/drive/tracker/create): POST - Create progress tracker spreadsheet
- [Init Tracker Headers](/drive/tracker/init-headers): POST - Set up tracker column headers
- [Append Tracker Row](/drive/tracker/append): POST - Append progress row to tracker

## Dashboard

- [Account Summary](/api/dashboard/summary): GET - KPIs and daily metrics for Meta Ads
- [Campaign List](/api/dashboard/campaigns): GET - Campaign performance breakdown

## LinkedIn Posting

- [Create Post](/api/posting/create): POST - Generate and schedule a LinkedIn post
- [View Queue](/api/posting/queue): GET - List scheduled/published posts
- [Get Post](/api/posting/{post_id}): GET - Get post details
- [Cancel Post](/api/posting/{post_id}/cancel): POST - Cancel a pending post

## Cold Email

- [Create Campaign](/api/cold-email/create-campaign): POST - Generate copy + create ESP campaign + upload leads
- [Generate Copy](/api/cold-email/generate-copy): POST - Generate email sequence copy only
- [Upload Leads](/api/cold-email/upload-leads): POST - Add leads to existing campaign
- [Launch Campaign](/api/cold-email/launch/{campaign_id}): POST - Launch a draft campaign
- [Pause Campaign](/api/cold-email/pause/{campaign_id}): POST - Pause an active campaign
- [Campaign Status](/api/cold-email/status/{campaign_id}): GET - Campaign analytics
- [List Accounts](/api/cold-email/accounts): GET - List connected email accounts

## Optional

- [API Health](/health): GET - Overall API health check
- [Secrets Health](/secrets/health): GET - Doppler connectivity check
- [List Secrets](/secrets/): GET - List available secret names
- [Get Secret](/secrets/{name}): GET - Retrieve a specific secret value
- [Full API Reference](/llms-full.txt): Complete endpoint documentation with params and curl examples
"""

LLMS_FULL_TXT = """\
# SS-Automation API

> Fulfillment pipeline API that transforms client interview transcripts into
> deployed landing pages, Meta Ads campaigns, and Google Ads campaigns.
> Multi-tenant: pass client_id to resolve per-client credentials from Supabase.

Base URL: https://ss-automation-production.up.railway.app
Auth: X-API-Key header required on all endpoints except /health, /llms.txt, /llms-full.txt
Content-Type: application/json (for all POST requests)

## Pipeline

### POST /output/run-pipeline

Run complete 8-step fulfillment pipeline from transcript to deployed ads.

**Request body:**
- `transcript` (string, required): Raw client interview transcript
- `client_id` (string, required): Client identifier for credential resolution
- `client_name` (string, optional): Hint for client name extraction
- `workspace_folder_id` (string, optional): Existing Google Drive workspace folder
- `config` (object, optional): Override pipeline config
  - `skip_meta_ads` (bool): Skip Step 7
  - `skip_google_ads` (bool): Skip Step 8
  - `ads.campaigns` (int): Number of campaigns
  - `ads.adsets_per_campaign` (int): Ad sets per campaign
  - `ads.ads_per_adset` (int): Ads per ad set
  - `ads.daily_budget_usd` (int): Daily budget in USD

**Response:**
- `success` (bool)
- `client_name` (string)
- `workspace` (object): {folder_url, tracker_url}
- `artifacts` (object): Per-step status — {status, data_link, error}
- `errors` (array): Error messages if any step failed
- `failed_at_step` (int | null)
- `total_duration_ms` (int)

```
curl -X POST https://ss-automation-production.up.railway.app/output/run-pipeline \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"client_id": "abc123", "transcript": "Client: Greenleaf Landscaping..."}'
```

### POST /output/fulfillment/extract-brief

Step 1: Extract structured client brief from interview transcript.

**Request body:**
- `transcript` (string, required): Raw interview text
- `client_name` (string, optional): Hint for client name

**Response:**
- `client_name` (string)
- `client_brief` (object): Structured brief with industry, core_promise, pain_points, etc.
- `step` (int): 1
- `step_name` (string): "Client Brief Extracted"

```
curl -X POST https://ss-automation-production.up.railway.app/output/fulfillment/extract-brief \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"transcript": "We are a landscaping company..."}'
```

### POST /output/generate/copy

Step 2: Generate messaging foundation + ad copy package.

**Request body:**
- `client_name` (string, optional): Client/business name (default: "Demo Client")
- `client_brief` (string | object, optional): Brief text or structured brief from Step 1
- `mock` (bool, optional): Force mock mode (returns template data without LLM)

**Response:**
- `success` (bool)
- `client_name` (string)
- `mode` (string): "live" or "mock"
- `copy_package` (object):
  - `messaging_foundation` (object): headline, subheadline, value_propositions
  - `landing_page_copy` (object): hero_headline, hero_subtext, cta_text
  - `meta_ad_copy` (object): primary_text_variations, headlines, descriptions, recommended_combinations
  - `google_ad_copy` (object): headlines, descriptions
- `tokens_used` (int, live mode only)

```
curl -X POST https://ss-automation-production.up.railway.app/output/generate/copy \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"client_name": "Greenleaf Landscaping", "client_brief": {"industry": "Landscaping", "core_promise": "Premium yard care"}}'
```

### POST /output/generate/page-spec

Step 3: Create landing page specification (14-section framework).

**Request body:**
- `client_name` (string, optional): Client/business name
- `client_brief` (object, optional): Brief from Step 1
- `copy_package` (object, optional): Copy package from Step 2
- `mock` (bool, optional): Force mock mode

**Response:**
- `success` (bool)
- `client_name` (string)
- `mode` (string): "live" or "mock"
- `page_specification` (object):
  - `design_tokens` (object): colors, typography
  - `sections` (array): Section specifications with layout and components
  - `imagery` (object): Image concepts and icon style
- `section_count` (int, live mode only)
- `tokens_used` (int, live mode only)

```
curl -X POST https://ss-automation-production.up.railway.app/output/generate/page-spec \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"client_name": "Greenleaf Landscaping", "client_brief": {}, "copy_package": {}}'
```

### POST /output/generate/campaigns

Step 4: Generate Meta + Google campaign structures.

**Request body:**
- `client_name` (string, optional): Client/business name
- `client_brief` (string | object, optional): Brief from Step 1
- `copy_package` (object, optional): Copy package from Step 2
- `image_urls` (array of string, optional): Image URLs from Step 5
- `mock` (bool, optional): Force mock mode

**Response:**
- `success` (bool)
- `client_name` (string)
- `mode` (string): "live" or "mock"
- `campaign_package` (object):
  - `meta_ads` (object): campaign, ad_sets, ads
  - `google_ads` (object): campaign, ad_groups, responsive_search_ads, extensions
  - `tracking` (object): meta_pixel, google_tag, utm_templates
- `tokens_used` (int, live mode only)

```
curl -X POST https://ss-automation-production.up.railway.app/output/generate/campaigns \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"client_name": "Greenleaf Landscaping", "client_brief": {}, "copy_package": {}}'
```

### POST /output/generate/landing-page

Step 5: Generate HTML landing page (does NOT deploy).

**Request body:**
- `client_name` (string, optional): Client/business name
- `client_brief` (object, optional): Brief from Step 1
- `copy_package` (object, optional): Copy package from Step 2 (required for copy)
- `page_spec` (object, optional): Page spec from Step 3 (required for design)
- `mock` (bool, optional): Force mock mode

**Response:**
- `success` (bool)
- `client_name` (string)
- `mode` (string): "live" or "mock"
- `html` (string): Generated HTML
- `html_size` (int): HTML byte size
- `local_path` (string | null): File path where HTML was saved
- `tokens_used` (int)
- `model` (string): LLM model used

```
curl -X POST https://ss-automation-production.up.railway.app/output/generate/landing-page \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"client_name": "Greenleaf Landscaping", "copy_package": {}, "page_spec": {}, "mock": true}'
```

### POST /output/deploy/landing-page

Step 6: Deploy landing page HTML to Vercel.

**Request body:**
- `client_id` (string, required): Client identifier for credential resolution
- `client_name` (string, required): Client/business name
- `html` (string, required): HTML content to deploy

**Response:**
- `success` (bool)
- `deployment_url` (string): Vercel deployment URL
- `deployment_id` (string)
- `project_name` (string)
- `html_size` (int)
- `status` (string): "completed" or "failed"
- `mode` (string)
- `error` (string | null)

```
curl -X POST https://ss-automation-production.up.railway.app/output/deploy/landing-page \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"client_id": "abc123", "client_name": "greenleaf-landscaping", "html": "<!DOCTYPE html>..."}'
```

### POST /output/create-ads

Step 7: Create Meta Ads campaign bundle via Marketing API.

**Request body:**
- `client_id` (string, required): Client identifier for credential resolution
- `client_name` (string, optional): Client/business name
- `landing_page_url` (string, optional): URL for ad destination
- `campaign_data` (object, optional): Campaign structure from Step 4
- `copy_package` (object, optional): Copy package from Step 2 for text resolution

**Response:** Campaign bundle result from Meta Marketing API.

```
curl -X POST https://ss-automation-production.up.railway.app/output/create-ads \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"client_id": "abc123", "client_name": "Greenleaf Landscaping", "landing_page_url": "https://greenleaf.vercel.app"}'
```

### POST /output/create-google-ads

Step 8: Create Google Ads campaigns from saved pipeline data.

**Request body:**
- `client_id` (string, required): Client identifier for credential resolution
- `run_id` (string, optional): Pipeline run ID to load data from
- `client_name` (string, optional): Client name to find latest completed run
- `landing_page_url` (string, optional): Override deployment URL from Step 6

Either `run_id` or `client_name` is required. If both provided, `run_id` takes priority.

**Response:**
- `success` (bool)
- `summary` (object): {campaigns, ad_groups, keywords, ads}
- `google_ads_url` (string)
- `source` (object): {run_id, client_name, steps_loaded}

```
curl -X POST https://ss-automation-production.up.railway.app/output/create-google-ads \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"client_id": "abc123", "client_name": "greenleaf_landscaping"}'
```

## Output Storage

### POST /output/store

Store a pipeline step's output data.

**Request body:**
- `step` (int, required): Step number (1-8)
- `step_name` (string, required): Step name (e.g., "Client Brief")
- `client_name` (string, required): Client/company name
- `data` (object, optional): Step output data

**Response:**
- `success` (bool)
- `output_id` (string)
- `step` (int)
- `step_name` (string)
- `timestamp` (string): ISO 8601
- `view_url` (string)

```
curl -X POST https://ss-automation-production.up.railway.app/output/store \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"step": 1, "step_name": "Client Brief", "client_name": "Greenleaf", "data": {"industry": "Landscaping"}}'
```

### GET /output/step/{step}/{client_name}

Retrieve output for a specific pipeline step.

**Path params:**
- `step` (int): Step number
- `client_name` (string): Client name

**Response:**
- `step` (int)
- `step_name` (string)
- `client_name` (string)
- `data` (object)
- `timestamp` (string)

```
curl https://ss-automation-production.up.railway.app/output/step/1/greenleaf \
  -H "X-API-Key: YOUR_API_KEY"
```

### GET /output/client/{client_name}

List all stored outputs for a client.

**Path params:**
- `client_name` (string): Client name

**Response:**
- `client_name` (string)
- `outputs` (array): [{step, step_name, timestamp}]
- `count` (int)

```
curl https://ss-automation-production.up.railway.app/output/client/greenleaf \
  -H "X-API-Key: YOUR_API_KEY"
```

### GET /output/job-status

Check async job status.

**Query params:**
- `job_id` (string, required): Job identifier

**Response:**
- `job_id` (string)
- `status` (string): "completed" or "not_found"

```
curl "https://ss-automation-production.up.railway.app/output/job-status?job_id=abc123" \
  -H "X-API-Key: YOUR_API_KEY"
```

## Google Drive

### POST /drive/health

Check Drive and Sheets API connectivity for a client.

**Request body:**
- `client_id` (string, required): Client identifier

**Response:**
- `status` (string): "healthy", "degraded", or "unhealthy"
- `drive_connected` (bool)
- `sheets_connected` (bool)
- `parent_folder_id` (string | null)
- `parent_folder_name` (string | null)

```
curl -X POST https://ss-automation-production.up.railway.app/drive/health \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"client_id": "abc123"}'
```

### POST /drive/archive

Create client workspace in Google Drive with folder structure and deliverables sheet.

**Request body:**
- `client_id` (string, required): Client identifier
- `client_name` (string, required): Client/company name
- `service_type` (string, optional): Folder template type (default: "NEW_BUSINESS")
- `fulfillment_name` (string, optional): Subfolder name
- `deliverables` (array, optional): [{name, type, url, status}]

**Response:**
- `success` (bool)
- `client_name` (string)
- `client_folder_id` (string)
- `client_folder_url` (string)
- `fulfillment_folder_id` (string)
- `fulfillment_folder_url` (string)
- `spreadsheet_id` (string | null)
- `spreadsheet_url` (string | null)
- `subfolders_created` (object)

```
curl -X POST https://ss-automation-production.up.railway.app/drive/archive \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"client_id": "abc123", "client_name": "Greenleaf Landscaping"}'
```

### POST /drive/tracker/create

Create or return a progress tracker spreadsheet.

**Request body:**
- `client_id` (string, required): Client identifier
- `client_name` (string, required): Client/company name
- `parent_folder_id` (string, optional): Folder to place tracker in

**Response:**
- `success` (bool)
- `spreadsheet_id` (string)
- `spreadsheet_url` (string)

```
curl -X POST https://ss-automation-production.up.railway.app/drive/tracker/create \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"client_id": "abc123", "client_name": "Greenleaf Landscaping"}'
```

### POST /drive/tracker/init-headers

Initialize column headers for a tracker spreadsheet.

**Request body:**
- `client_id` (string, required): Client identifier
- `spreadsheet_id` (string, required): Tracker spreadsheet ID

**Response:**
- `success` (bool)

```
curl -X POST https://ss-automation-production.up.railway.app/drive/tracker/init-headers \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"client_id": "abc123", "spreadsheet_id": "1a2b3c..."}'
```

### POST /drive/tracker/append

Append a progress row to a tracker spreadsheet.

**Request body:**
- `client_id` (string, required): Client identifier
- `spreadsheet_id` (string, required): Tracker spreadsheet ID
- `step` (string, required): Step name (e.g., "Step 1: Client Brief")
- `status` (string, optional): Status text (default: "In Progress")
- `details` (string, optional): Additional details
- `data_link` (string, optional): Link to output data (default: "-")

**Response:**
- `success` (bool)
- `updated_rows` (int)

```
curl -X POST https://ss-automation-production.up.railway.app/drive/tracker/append \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"client_id": "abc123", "spreadsheet_id": "1a2b3c...", "step": "Step 1: Client Brief", "status": "Complete"}'
```

## Dashboard

### GET /api/dashboard/summary

Account-level KPIs and daily time series for Meta Ads charts.

**Query params:**
- `date_preset` (string, optional): "last_7d", "last_14d", "last_30d", "this_month" (default: "last_30d")
- `since` (string, optional): Start date YYYY-MM-DD (use with `until`)
- `until` (string, optional): End date YYYY-MM-DD (use with `since`)

**Response:**
- `date_preset` (string)
- `kpis` (array): [{label, value, formatted, delta}] — Spend, Conversions, CPA, CTR, CPC, CPM, Impressions, Reach
- `daily` (array): [{date, spend, impressions, clicks, ctr, cpc, conversions}]

```
curl "https://ss-automation-production.up.railway.app/api/dashboard/summary?date_preset=last_7d" \
  -H "X-API-Key: YOUR_API_KEY"
```

### GET /api/dashboard/campaigns

Campaign-level performance data.

**Query params:**
- `date_preset` (string, optional): Same as summary endpoint
- `since` (string, optional): Start date YYYY-MM-DD
- `until` (string, optional): End date YYYY-MM-DD

**Response:**
- `date_preset` (string)
- `campaigns` (array): [{campaign_id, name, status, spend, impressions, clicks, ctr, cpc, reach, conversions}]

```
curl "https://ss-automation-production.up.railway.app/api/dashboard/campaigns?date_preset=last_30d" \
  -H "X-API-Key: YOUR_API_KEY"
```

## LinkedIn Posting

### POST /api/posting/create

Generate LinkedIn post content from context and schedule it.

**Request body:**
- `account_id` (string, required): Unipile account ID
- `context_items` (array, required): Context for generation, each item:
  - `type` (string, required): "topic", "talking_point", "article_link", "note", or "quote"
  - `content` (string, required): The context content
  - `priority` (int, optional): 1-10, 1=highest (default: 1)
- `tone` (string, optional): "professional", "thought_leadership", "casual", "storytelling", "educational" (default: "professional")
- `scheduled_at` (string, required): ISO 8601 datetime, must be in the future (UTC)
- `max_length` (int, optional): Max post characters, 100-3000 (default: 1300)
- `hashtag_count` (int, optional): Number of hashtags, 0-10 (default: 3)
- `include_cta` (bool, optional): Include call-to-action (default: false)
- `custom_instructions` (string, optional): Additional instructions for LLM

**Response:**
- `id` (string): Scheduled post ID
- `account_id` (string)
- `status` (string): "pending"
- `content_text` (string): Generated post text
- `scheduled_at` (string): ISO 8601
- `created_at` (string): ISO 8601

```
curl -X POST https://ss-automation-production.up.railway.app/api/posting/create \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"account_id": "unipile_123", "context_items": [{"type": "topic", "content": "AI in marketing"}], "tone": "thought_leadership", "scheduled_at": "2025-06-01T14:00:00Z"}'
```

### GET /api/posting/queue

List scheduled posts with optional filters.

**Query params:**
- `status` (string, optional): Filter by status — "pending", "publishing", "published", "failed", "cancelled"
- `account_id` (string, optional): Filter by account ID
- `limit` (int, optional): Max results, 1-200 (default: 50)

**Response:**
- `count` (int)
- `posts` (array): [{id, account_id, status, content_text, scheduled_at, created_at}]

```
curl "https://ss-automation-production.up.railway.app/api/posting/queue?status=pending&limit=10" \
  -H "X-API-Key: YOUR_API_KEY"
```

### GET /api/posting/{post_id}

Get full detail of a scheduled post.

**Path params:**
- `post_id` (string): Scheduled post ID

**Response:**
- `id`, `account_id`, `status`, `content_text`, `hashtags`, `context_items`, `tone`
- `custom_instructions`, `scheduled_at`, `published_at`, `unipile_post_id`
- `error_message`, `retry_count`, `created_at`, `updated_at`

```
curl https://ss-automation-production.up.railway.app/api/posting/abc123 \
  -H "X-API-Key: YOUR_API_KEY"
```

### POST /api/posting/{post_id}/cancel

Cancel a pending scheduled post.

**Path params:**
- `post_id` (string): Scheduled post ID

**Response:**
- `status` (string): "cancelled"
- `post_id` (string)

Returns 409 if post is not in PENDING status.

```
curl -X POST https://ss-automation-production.up.railway.app/api/posting/abc123/cancel \
  -H "X-API-Key: YOUR_API_KEY"
```

## Cold Email

### POST /api/cold-email/create-campaign

Full flow: generate email copy via LLM, create ESP campaign, upload leads.

**Request body:**
- `campaign_name` (string, required): Campaign name
- `brief` (object, required):
  - `business_name` (string, required): Sender's business name
  - `industry` (string, optional): Sender's industry
  - `value_proposition` (string, required): Core value proposition
  - `target_persona` (string, required): Who are we emailing
  - `pain_points` (array of string, optional): Target's pain points
  - `proof_points` (array of string, optional): Social proof, results
  - `cta` (string, optional): Call-to-action (default: "book a quick call")
  - `tone` (string, optional): Email tone (default: "professional but conversational")
  - `sequence_length` (int, optional): Emails in sequence, 1-7 (default: 3)
- `leads` (array, required): [{email, first_name, last_name, company, title, custom_variables}]
- `email_account_ids` (array of string, optional): Sending account IDs (empty = use all)
- `auto_launch` (bool, optional): Launch immediately (default: false)
- `provider` (string, optional): ESP provider (default: "instantly")

**Response:**
- `campaign_id` (string)
- `provider` (string)
- `status` (string)
- `message` (string)
- `provider_url` (string)
- `leads_uploaded` (int)
- `leads_failed` (int)
- `sequence_steps` (int)
- `output_path` (string)

```
curl -X POST https://ss-automation-production.up.railway.app/api/cold-email/create-campaign \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"campaign_name": "Q1 Outreach", "brief": {"business_name": "Acme", "value_proposition": "Cut costs 40%", "target_persona": "CFOs at mid-market SaaS"}, "leads": [{"email": "jane@example.com", "first_name": "Jane"}]}'
```

### POST /api/cold-email/generate-copy

Generate email sequences only (no ESP interaction).

**Request body:**
- `brief` (object, required): Same CampaignBrief schema as create-campaign

**Response:**
- `steps` (array): [{step, delay_days, subject, body, variant_subjects}]
- `strategy_rationale` (string)
- `model` (string)
- `total_tokens` (int)

```
curl -X POST https://ss-automation-production.up.railway.app/api/cold-email/generate-copy \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"brief": {"business_name": "Acme", "value_proposition": "Cut costs 40%", "target_persona": "CFOs at mid-market SaaS"}}'
```

### POST /api/cold-email/upload-leads

Add leads to an existing campaign.

**Request body:**
- `campaign_id` (string, required): ESP campaign ID
- `leads` (array, required): [{email, first_name, last_name, company, title, custom_variables}]
- `provider` (string, optional): ESP provider (default: "instantly")

**Response:**
- `campaign_id` (string)
- `total_leads` (int)
- `uploaded` (int)
- `failed` (int)
- `errors` (array of string)

```
curl -X POST https://ss-automation-production.up.railway.app/api/cold-email/upload-leads \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{"campaign_id": "camp_123", "leads": [{"email": "john@example.com"}]}'
```

### POST /api/cold-email/launch/{campaign_id}

Launch a draft campaign.

**Path params:**
- `campaign_id` (string): ESP campaign ID

**Query params:**
- `provider` (string, optional): ESP provider (default: "instantly")

**Response:**
- `campaign_id` (string)
- `status` (string)
- `message` (string)

```
curl -X POST "https://ss-automation-production.up.railway.app/api/cold-email/launch/camp_123?provider=instantly" \
  -H "X-API-Key: YOUR_API_KEY"
```

### POST /api/cold-email/pause/{campaign_id}

Pause an active campaign.

**Path params:**
- `campaign_id` (string): ESP campaign ID

**Query params:**
- `provider` (string, optional): ESP provider (default: "instantly")

**Response:**
- `campaign_id` (string)
- `status` (string)
- `message` (string)

```
curl -X POST "https://ss-automation-production.up.railway.app/api/cold-email/pause/camp_123?provider=instantly" \
  -H "X-API-Key: YOUR_API_KEY"
```

### GET /api/cold-email/status/{campaign_id}

Get campaign status and analytics.

**Path params:**
- `campaign_id` (string): ESP campaign ID

**Query params:**
- `provider` (string, optional): ESP provider (default: "instantly")

**Response:**
- `campaign_id` (string)
- `status` (string)
- `leads_count` (int)
- `emails_sent` (int)
- `opens` (int)
- `replies` (int)
- `bounces` (int)

```
curl "https://ss-automation-production.up.railway.app/api/cold-email/status/camp_123?provider=instantly" \
  -H "X-API-Key: YOUR_API_KEY"
```

### GET /api/cold-email/accounts

List connected email sending accounts.

**Query params:**
- `provider` (string, optional): ESP provider (default: "instantly")

**Response:**
- `accounts` (array): Account objects from ESP
- `count` (int)

```
curl "https://ss-automation-production.up.railway.app/api/cold-email/accounts?provider=instantly" \
  -H "X-API-Key: YOUR_API_KEY"
```

## Optional

### GET /health

Overall API health check. No authentication required.

**Response:**
- `status` (string): "healthy"
- `service` (string): "ss-automation-api"

```
curl https://ss-automation-production.up.railway.app/health
```

### GET /secrets/health

Check if Doppler secrets are accessible.

**Response:**
- `status` (string): "healthy"
- `doppler_configured` (bool)
- `available_secrets` (int)

```
curl https://ss-automation-production.up.railway.app/secrets/health \
  -H "X-API-Key: YOUR_API_KEY"
```

### GET /secrets/

List secret names available via API (values not included).

**Response:**
- `allowed_secrets` (array of string)
- `note` (string)

```
curl https://ss-automation-production.up.railway.app/secrets/ \
  -H "X-API-Key: YOUR_API_KEY"
```

### GET /secrets/{name}

Retrieve a specific secret value. Only whitelisted names allowed.

**Path params:**
- `name` (string): Secret name (e.g., "META_ACCESS_TOKEN")

**Response:**
- `name` (string)
- `value` (string)

Returns 403 if name not in whitelist, 404 if not set.

```
curl https://ss-automation-production.up.railway.app/secrets/META_ACCESS_TOKEN \
  -H "X-API-Key: YOUR_API_KEY"
```
"""


@router.get("/llms.txt", response_class=PlainTextResponse)
async def llms_txt():
    """Machine-readable API index following the llms.txt specification."""
    return LLMS_TXT


@router.get("/llms-full.txt", response_class=PlainTextResponse)
async def llms_full_txt():
    """Full API reference with params, types, and curl examples."""
    return LLMS_FULL_TXT
