---
title: Meta Ads to GoHighLevel CRM Integration
focus: workflow
date: 2026-01-14
status: draft
tags: [meta-ads, gohighlevel, crm, integration]
---

# Workflow Specification: Meta Ads → GoHighLevel CRM Integration

## Goal

**What does this workflow accomplish?**

Connect Meta Ads data to GoHighLevel (GHL) CRM to sync ad campaign performance data and enable lead attribution. This extends the existing Meta Ads → Google Sheets pipeline to also push data to GHL for CRM-based tracking and automation.

**Current State**:
- `meta_to_sheets.py` fetches Meta Ads data and writes to Google Sheets
- `meta_ads_parser.py` parses Meta Graph API responses
- No CRM integration exists

**Target State**:
- Same Meta Ads data flows to both Google Sheets AND GoHighLevel
- Campaign/ad performance data available in GHL for reporting
- Foundation for lead attribution (future: match leads to ad source)

---

## Integration Approaches

### Option A: Push Ad Metrics as Custom Values (Recommended for Start)

**Description**: Store ad performance metrics in GHL custom fields on contacts/opportunities

**Data flow**:
```
Meta Ads API → Python Parser → [Google Sheets, GoHighLevel Custom Fields]
```

**Use case**: Track which ads are performing, update dashboards in GHL

**Pros**:
- Simplest to implement
- No contact matching needed initially
- Data visible in GHL reporting

**Cons**:
- Requires custom field setup in GHL
- Not directly tied to individual leads

---

### Option B: Lead Attribution via UTM Tracking (Future Enhancement)

**Description**: Match GHL contacts to ad campaigns via UTM parameters

**Data flow**:
```
User clicks ad (with UTM) → GHL landing page → GHL contact created (UTM stored)
                                                       ↓
Meta Ads API → Python → Match contact.source to campaign → Update contact with ad data
```

**Use case**: Know which ad generated each lead, calculate true ROAS

**Pros**:
- True lead-level attribution
- Calculate cost per lead per ad
- Enable ad optimization based on lead quality

**Cons**:
- Requires UTM setup on all ads
- More complex matching logic
- Depends on GHL capturing UTM data correctly

---

### Option C: Sync as GHL Opportunities (Pipeline Tracking)

**Description**: Create GHL opportunities for each campaign/ad with metrics

**Data flow**:
```
Meta Ads API → Python → Create/Update GHL Opportunity per campaign
```

**Use case**: Track ad campaigns as "deals" in pipeline

**Pros**:
- Familiar pipeline view for marketers
- Can track campaign lifecycle
- Easy reporting in GHL

**Cons**:
- Conceptual mismatch (ads aren't really "opportunities")
- Clutter in pipeline view

---

## Recommended Implementation: Option A First

Start with Option A (push metrics as custom values), then layer on Option B (lead attribution) as enhancement.

---

## GoHighLevel API Requirements

### Authentication

**Method**: OAuth 2.0 or Private Integration Token

**Required credentials**:
```
GHL_ACCESS_TOKEN      # OAuth access token OR Private Integration token
GHL_LOCATION_ID       # Sub-account location ID
```

**Token management**:
- Private Integration tokens should be rotated every 90 days
- OAuth tokens require refresh flow

### API Endpoint

**Base URL**: `https://services.leadconnectorhq.com`

**Headers**:
```
Authorization: Bearer {GHL_ACCESS_TOKEN}
Content-Type: application/json
Version: 2021-07-28
```

**Rate limits**: 100 requests per 10 seconds per app per resource

### Custom Fields Setup (Required in GHL)

Create custom fields in GoHighLevel to store ad metrics:

| Field Name | Field Key | Type | Description |
|------------|-----------|------|-------------|
| Meta Ad Campaign | `meta_campaign` | Text | Campaign name |
| Meta Ad Name | `meta_ad_name` | Text | Ad name |
| Meta Impressions | `meta_impressions` | Number | Total impressions |
| Meta Clicks | `meta_clicks` | Number | Total clicks |
| Meta Spend | `meta_spend` | Number | Total spend ($) |
| Meta CTR | `meta_ctr` | Number | Click-through rate (%) |
| Meta CPC | `meta_cpc` | Number | Cost per click ($) |
| Meta Conversions | `meta_conversions` | Number | Total conversions |
| Meta Last Updated | `meta_updated` | Date | Last sync timestamp |

---

## Workflow Diagram

```
                    ┌─────────────────────────┐
                    │     Meta Ads API        │
                    │  (existing connection)  │
                    └───────────┬─────────────┘
                                │
                                ▼
                    ┌─────────────────────────┐
                    │   MetaAdsDataParser     │
                    │  (existing - no change) │
                    └───────────┬─────────────┘
                                │
                    ┌───────────┴───────────┐
                    │                       │
                    ▼                       ▼
        ┌─────────────────────┐  ┌─────────────────────┐
        │  MetaAdsSheetWriter │  │  GoHighLevelWriter  │
        │    (existing)       │  │      (NEW)          │
        └─────────────────────┘  └──────────┬──────────┘
                                            │
                                            ▼
                                 ┌─────────────────────┐
                                 │  GHL API            │
                                 │  POST /contacts/    │
                                 │  (create/update)    │
                                 └─────────────────────┘
```

---

## Implementation Components

### 1. New File: `ghl_writer.py`

**Purpose**: Write Meta Ads data to GoHighLevel

**Class structure**:
```python
class GoHighLevelWriter:
    """
    Write Meta Ads data to GoHighLevel CRM.

    Authentication (Principle #24 - External Service Credential Isolation):
    - Uses GHL_ACCESS_TOKEN from environment
    - Validates token at startup

    Error Handling (Principle #8 - Error Handling Duality):
    - Raises exceptions on auth failures (fail fast)
    - Collects errors for batch operations (continue processing)
    """

    def __init__(self, access_token: str, location_id: str):
        """Initialize GHL client with credentials."""

    def validate_connection(self) -> bool:
        """Test API connection (fail fast at startup)."""

    def upsert_campaign_metrics(self, parsed_ad: dict) -> dict:
        """Create or update campaign metrics in GHL."""

    def sync_all_ads(self, parsed_ads: list) -> dict:
        """Sync all parsed ads to GHL, return success/error counts."""
```

### 2. Update: `src/config.py`

**New configuration**:
```python
# GoHighLevel Configuration
GHL_ACCESS_TOKEN = os.environ.get("GHL_ACCESS_TOKEN")
GHL_LOCATION_ID = os.environ.get("GHL_LOCATION_ID")
GHL_ENABLED = os.environ.get("GHL_ENABLED", "false").lower() == "true"
```

### 3. Update: `meta_to_sheets.py`

**Extend main() to include GHL sync**:
```python
def main():
    # ... existing Meta API fetch and parse ...

    # Step 4: Write to Google Sheets (existing)
    writer.run_full_update(rows)

    # Step 5: Sync to GoHighLevel (NEW)
    if GHL_ENABLED:
        ghl_writer = GoHighLevelWriter(GHL_ACCESS_TOKEN, GHL_LOCATION_ID)
        ghl_writer.sync_all_ads(parsed_ads)
```

### 4. Update: `.env.example`

**Add GHL configuration**:
```bash
# GoHighLevel CRM Integration
GHL_ACCESS_TOKEN=your_private_integration_token_here
GHL_LOCATION_ID=your_location_id_here
GHL_ENABLED=false
```

---

## API Integration Details

### Create/Update Contact with Ad Metrics

**Endpoint**: `POST /contacts/upsert`

**Request**:
```json
{
  "locationId": "{{GHL_LOCATION_ID}}",
  "email": "campaign-metrics@internal.placeholder",
  "firstName": "Meta Campaign",
  "lastName": "{{campaign_name}}",
  "customField": {
    "meta_campaign": "Summer Sale 2025",
    "meta_ad_name": "Video Ad - Product Demo",
    "meta_impressions": 15000,
    "meta_clicks": 450,
    "meta_spend": 125.50,
    "meta_ctr": 3.0,
    "meta_cpc": 0.28,
    "meta_conversions": 23,
    "meta_updated": "2026-01-14"
  }
}
```

**Response** (201 Created):
```json
{
  "contact": {
    "id": "contact_id_here",
    "locationId": "location_id",
    "firstName": "Meta Campaign",
    "lastName": "Summer Sale 2025",
    "customFields": [...]
  }
}
```

### Alternative: Use Tags Instead of Custom Fields

If custom fields are complex, use tags to track campaigns:

```json
{
  "locationId": "{{GHL_LOCATION_ID}}",
  "tags": ["meta-campaign:summer-sale", "meta-ad:video-demo"]
}
```

---

## Error Handling Strategy

### Connection Errors (Fail Fast)
```python
def validate_connection(self):
    """Fail fast if GHL is unreachable."""
    response = requests.get(f"{self.base_url}/locations/{self.location_id}")
    if response.status_code == 401:
        raise ValueError("GHL_ACCESS_TOKEN invalid or expired")
    if response.status_code == 404:
        raise ValueError(f"GHL_LOCATION_ID not found: {self.location_id}")
```

### Batch Processing Errors (Collect and Continue)
```python
def sync_all_ads(self, parsed_ads):
    """Collect errors but continue processing."""
    results = {"success": [], "errors": []}

    for ad in parsed_ads:
        try:
            result = self.upsert_campaign_metrics(ad)
            results["success"].append(result)
        except Exception as e:
            results["errors"].append({"ad": ad["ad_name"], "error": str(e)})

    return results
```

### Rate Limit Handling
```python
def _make_request(self, method, endpoint, data=None):
    """Handle rate limits with exponential backoff."""
    for attempt in range(3):
        response = requests.request(method, endpoint, json=data, headers=self.headers)

        if response.status_code == 429:  # Rate limited
            wait_time = 2 ** attempt
            logger.warning(f"Rate limited, waiting {wait_time}s...")
            time.sleep(wait_time)
            continue

        return response

    raise Exception("Rate limit exceeded after 3 retries")
```

---

## Testing Strategy

### Unit Tests
- `test_ghl_writer.py`: Mock GHL API responses
- Test custom field mapping
- Test error handling

### Integration Tests (Manual)
1. Create test contact in GHL sandbox
2. Run sync with mock Meta data
3. Verify custom fields updated
4. Verify rate limit handling

### Verification Checklist
- [ ] GHL_ACCESS_TOKEN validated at startup
- [ ] GHL_LOCATION_ID exists
- [ ] Custom fields created in GHL
- [ ] Data appears in GHL contact
- [ ] Rate limits handled gracefully

---

## Open Questions

- [ ] **Custom Field IDs**: Need to discover actual field keys after creating fields in GHL (they're random strings like `IvYfCvMkhGap6sTe1Uql`)
- [ ] **Data Model**: Store as single "metrics summary" contact OR one contact per campaign?
- [ ] **Sync Frequency**: On-demand with script run? Or scheduled?
- [ ] **Historical Data**: Keep history of daily metrics or just latest?
- [ ] **Lead Attribution**: Implement Option B (UTM tracking) in v2?

---

## Next Steps

1. **Setup**
   - [ ] Create Private Integration in GHL
   - [ ] Get location ID from GHL
   - [ ] Create custom fields for ad metrics

2. **Implementation**
   - [ ] Create `ghl_writer.py`
   - [ ] Update `src/config.py`
   - [ ] Update `meta_to_sheets.py`
   - [ ] Update `.env.example`

3. **Testing**
   - [ ] Test with mock data
   - [ ] Test with real GHL sandbox
   - [ ] Verify data in GHL UI

4. **Documentation**
   - [ ] Add GHL setup to docs/GOOGLE_SETUP.md (rename to SETUP.md?)
   - [ ] Document custom field creation process

---

## References

- [GoHighLevel API Documentation](https://marketplace.gohighlevel.com/docs/)
- [Create Contact Endpoint](https://marketplace.gohighlevel.com/docs/ghl/contacts/create-contact/index.html)
- [Private Integrations Guide](https://help.gohighlevel.com/support/solutions/articles/155000003054-private-integrations-everything-you-need-to-know)
- [Custom Fields V2 API](https://marketplace.gohighlevel.com/docs/ghl/custom-fields/custom-fields-v-2-api/index.html)

---

*Specification: workflow*
*Created: 2026-01-14*
*Status: Draft - Ready for review*
