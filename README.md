# Meta Ads → Google Sheets Automation

Automated daily sync of Meta (Facebook) Ads campaign metrics to Google Sheets dashboard.

---

## 🚀 Quick Start

**New to this project?** Follow these 3 steps:

### 1. Run Setup Wizard (Interactive Guide)

```bash
cd /home/anak/dev/ss-automation
python setup_wizard.py
```

The wizard will guide you through:
- Creating Google Cloud project (free)
- Setting up Google Sheets API
- Creating service account credentials
- Testing authentication

**⏱️ Time: ~10 minutes | 💰 Cost: $0**

### 2. Or Follow Manual Steps

**Step-by-step guide**: [`docs/GOOGLE_SETUP.md`](docs/GOOGLE_SETUP.md)

**Quick version**:
```bash
# 1. Install dependencies
pip install gspread google-auth

# 2. Create credentials (follow docs/GOOGLE_SETUP.md)
# 3. Download credentials.json to project root

# 4. Test credentials
python test_credentials.py

# 5. Run demo
python meta_to_sheets.py
```

### 3. Need Help?

- **Setup issues?** → [`docs/GOOGLE_SETUP.md`](docs/GOOGLE_SETUP.md) (Troubleshooting section)
- **Testing credentials?** → `python test_credentials.py`
- **Understanding the code?** → See [Features](#features) section below

---

## Architecture Decision

This implementation uses **gspread + Python** (not Google Apps Script) as documented in:
- `.claude/journals/architecture/2026-01-09-chose-gspread-python-over-apps-script-for-sheets-automation.md`
- `.claude/validations/2026-01-09-google-apps-script-required-for-automation.md`

**Why Python over Apps Script?**
- ✅ External API integration (Meta Graph API)
- ✅ Powerful data manipulation (pandas)
- ✅ Version control (git)
- ✅ Comprehensive testing (pytest)
- ✅ Flexible execution (local, Lambda, GitHub Actions)

---

## Project Structure

```
ss-automation/
├── mock_meta_api_data.json      # Sample Meta API response
├── meta_ads_parser.py           # Parse Meta API → structured data
├── meta_to_sheets.py            # Write to Google Sheets with gspread
├── requirements.txt             # Python dependencies
└── credentials.json             # Google Service Account (gitignored)
```

---

## Features

### 📊 Data Parsing (`meta_ads_parser.py`)

**Type System Integration** (CLAUDE.md Principle #4):
- Converts Meta API string numbers → proper numeric types
- `impressions`: str → int
- `clicks`: str → int
- `spend`: str → Decimal (currency precision)
- `ctr`: str → float
- `cpc`: str → Decimal

**Defensive Programming** (CLAUDE.md Principle #1):
- Validates required fields exist
- Handles missing action types gracefully
- Fails fast on malformed data
- Extracts conversion funnel metrics from actions array

**Extracted Metrics**:
- Basic: Impressions, Clicks, Spend, CTR, CPC
- Conversions: View Content, Add to Cart, Initiate Checkout, Purchase
- Engagement: Link Clicks, Landing Page Views, Video Views
- Calculated: Total Conversions, Conversion Rate

### 📝 Google Sheets Writing (`meta_to_sheets.py`)

**Features**:
- Header row with 17 columns
- Automatic type conversion for Sheets API
- Currency formatting (Spend, CPC)
- Percentage formatting (CTR, Conversion Rate)
- Summary row with totals and averages
- Error handling with clear messages

---

## Setup

### 1. Install Dependencies

```bash
pip install gspread gspread-formatting google-auth
```

### 2. Create Google Cloud Service Account

**Step-by-step**:
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create new project (or select existing)
3. Enable **Google Sheets API**
4. Enable **Google Drive API**
5. Create Service Account:
   - Go to IAM & Admin → Service Accounts
   - Click "Create Service Account"
   - Name: `meta-ads-automation`
   - Grant role: None needed (sheet-level permissions)
6. Create Key:
   - Click on service account
   - Keys tab → Add Key → Create new key
   - Type: JSON
   - Download as `credentials.json`
7. Copy service account email (looks like: `meta-ads-automation@project-id.iam.gserviceaccount.com`)

### 3. Share Google Sheet

1. Open your Google Sheet (Ad Metrics Dashboard)
2. Click "Share"
3. Paste service account email
4. Grant "Editor" access
5. Done - no password required!

### 4. Configure Sheet Name

Edit `meta_to_sheets.py`:
```python
writer = MetaAdsSheetWriter(
    credentials_path='credentials.json',
    sheet_name='YOUR_SHEET_NAME_HERE'  # ← Change this
)
```

---

## Usage

### Run Demo (with mock data)

```bash
python meta_to_sheets.py
```

**Output**:
```
================================================================================
META ADS → GOOGLE SHEETS AUTOMATION
================================================================================

📥 Loading Meta API data...
✅ Loaded 3 ads from Meta API

🔄 Parsing Meta API response...
✅ Parsed 3 rows ready for Sheets

📋 Setting up Google Sheets connection...
✅ Connected to sheet: Ad Metrics Dashboard

📝 Writing headers: 17 columns
✅ Headers written

📊 Writing 3 rows of ad data...
✅ Wrote 3 rows

💲 Formatting currency columns...
✅ Currency formatting applied

📈 Formatting percentage columns...
✅ Percentage formatting applied

📋 Adding summary row (rows 2-4)...
✅ Summary row added at row 6

================================================================================
✅ GOOGLE SHEETS UPDATE COMPLETE
================================================================================
```

### Parse Data Only

```bash
python meta_ads_parser.py
```

Shows parsed data structure without writing to Sheets.

---

## Google Sheets Output

### Columns (17 total)

| Column | Name | Type | Format | Description |
|--------|------|------|--------|-------------|
| A | Date | Date | YYYY-MM-DD | Campaign date |
| B | Campaign | Text | - | Campaign name |
| C | Ad Name | Text | - | Ad creative name |
| D | Impressions | Number | #,##0 | Total impressions |
| E | Clicks | Number | #,##0 | Total clicks |
| F | Spend | Currency | $#,##0.00 | Ad spend |
| G | CTR (%) | Percent | 0.00% | Click-through rate |
| H | CPC | Currency | $#,##0.00 | Cost per click |
| I | Total Conversions | Number | #,##0 | All conversion types |
| J | Conversion Rate (%) | Percent | 0.00% | Conversions / Clicks |
| K | Link Clicks | Number | #,##0 | Outbound clicks |
| L | Landing Page Views | Number | #,##0 | Page loads |
| M | Video Views | Number | #,##0 | 3-second views |
| N | View Content | Number | #,##0 | Product views |
| O | Add to Cart | Number | #,##0 | Cart additions |
| P | Initiate Checkout | Number | #,##0 | Checkout starts |
| Q | Purchases | Number | #,##0 | Completed orders |

### Example Output

```
Date       | Campaign               | Ad Name           | Impressions | Clicks | Spend  | CTR (%) | ...
-----------|------------------------|-------------------|-------------|--------|--------|---------|----
2025-09-01 | Conversion - Karlsruhe | Ad Video 1        | 198         | 6      | $10.13 | 3.03%   | ...
2025-09-01 | Conversion - Karlsruhe | Ad Video 2        | 239         | 9      | $5.93  | 3.77%   | ...
2025-09-01 | Conversion - Karlsruhe | Ad Video 3        | 82          | 3      | $3.73  | 3.66%   | ...
-----------|------------------------|-------------------|-------------|--------|--------|---------|----
TOTAL      |                        |                   | 519         | 18     | $19.79 | 3.47%   | ...
```

---

## Meta Graph API Integration

### Current: Mock Data

Using `mock_meta_api_data.json` for development and testing.

### Next: Live API Integration

Replace mock data with real Meta Graph API calls:

```python
import requests

def fetch_meta_ads(access_token: str, ad_account_id: str, date_preset: str = 'today'):
    """
    Fetch ad insights from Meta Graph API.

    Args:
        access_token: Meta API access token
        ad_account_id: Ad account ID (act_123456789)
        date_preset: Date range (today, yesterday, last_7d, etc.)

    Returns:
        Meta API response (same format as mock data)
    """
    url = f'https://graph.facebook.com/v18.0/{ad_account_id}/insights'

    params = {
        'access_token': access_token,
        'date_preset': date_preset,
        'level': 'ad',
        'fields': ','.join([
            'campaign_name',
            'ad_name',
            'impressions',
            'clicks',
            'spend',
            'ctr',
            'cpc',
            'actions',
            'date_start',
            'date_stop'
        ])
    }

    response = requests.get(url, params=params)
    response.raise_for_status()

    return [response.json()]  # Wrap in list to match mock format

# Usage
meta_response = fetch_meta_ads(
    access_token='YOUR_ACCESS_TOKEN',
    ad_account_id='act_YOUR_ACCOUNT_ID'
)

parser = MetaAdsDataParser(meta_response)
rows = parser.to_sheets_rows()
```

**Authentication**:
- Get access token from [Meta for Developers](https://developers.facebook.com/tools/explorer/)
- For production, use long-lived token or Business Manager app

---

## Scheduling Options

### Option 1: Local Cron (Free, Simple)

**Setup**:
```bash
crontab -e
```

**Daily at 8 AM**:
```cron
0 8 * * * cd /home/anak/dev/ss-automation && /usr/bin/python3 meta_to_sheets.py >> /var/log/meta-sheets.log 2>&1
```

**Pros**: Free, simple, reliable
**Cons**: Requires always-on machine

### Option 2: AWS Lambda (Scalable, ~$1-5/month)

**Setup**:
1. Package code + dependencies as Lambda layer
2. Set environment variables (access token, sheet name)
3. Create EventBridge rule (daily trigger)
4. Deploy via Terraform or AWS CLI

**Pros**: Serverless, auto-scaling, low cost
**Cons**: Setup complexity, AWS knowledge required

### Option 3: GitHub Actions (Free Tier, 2000 min/month)

**Setup** (`.github/workflows/daily-sync.yml`):
```yaml
name: Daily Meta Ads Sync

on:
  schedule:
    - cron: '0 8 * * *'  # Daily at 8 AM UTC
  workflow_dispatch:  # Manual trigger

jobs:
  sync:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run sync
        env:
          META_ACCESS_TOKEN: ${{ secrets.META_ACCESS_TOKEN }}
          GOOGLE_CREDENTIALS: ${{ secrets.GOOGLE_CREDENTIALS }}
        run: python meta_to_sheets.py
```

**Secrets** (Settings → Secrets → Actions):
- `META_ACCESS_TOKEN`: Meta API token
- `GOOGLE_CREDENTIALS`: contents of `credentials.json`

**Pros**: Free, easy CI/CD, git integration
**Cons**: Public repo or paid GitHub (private)

---

## Testing

### Unit Tests (Parsing Logic)

```python
# test_meta_ads_parser.py
import pytest
from meta_ads_parser import MetaAdsDataParser

def test_parse_single_ad():
    """Test parsing single ad with type conversion."""
    mock_response = [{
        "data": [{
            "campaign_name": "Test Campaign",
            "ad_name": "Test Ad",
            "impressions": "100",  # String
            "clicks": "5",         # String
            "spend": "10.50",      # String
            "ctr": "5.0",
            "cpc": "2.1",
            "actions": [
                {"action_type": "link_click", "value": "3"}
            ],
            "date_start": "2025-01-09",
            "date_stop": "2025-01-09"
        }]
    }]

    parser = MetaAdsDataParser(mock_response)
    parsed = parser.parse_all_ads()[0]

    # Verify type conversions
    assert parsed['impressions'] == 100  # int
    assert parsed['clicks'] == 5  # int
    assert float(parsed['spend']) == 10.50  # Decimal → float
    assert parsed['actions']['link_click'] == 3  # int

def test_handle_missing_actions():
    """Test defensive handling of missing actions."""
    mock_response = [{
        "data": [{
            "campaign_name": "Test",
            "ad_name": "Test",
            "impressions": "100",
            "clicks": "5",
            "spend": "10.00",
            "ctr": "5.0",
            "cpc": "2.0",
            "actions": [],  # Empty actions
            "date_start": "2025-01-09",
            "date_stop": "2025-01-09"
        }]
    }]

    parser = MetaAdsDataParser(mock_response)
    parsed = parser.parse_all_ads()[0]

    # Should handle gracefully
    assert parsed['conversions'] == 0
    assert parsed['conversion_rate'] == 0.0
```

**Run tests**:
```bash
pytest test_meta_ads_parser.py -v
```

### Integration Tests (Sheets Writing)

Mock gspread to test writing logic without actually calling Google API.

---

## Error Handling

### Defensive Patterns (CLAUDE.md Principle #1)

**Validation at boundaries**:
```python
# Validate credentials exist
if not Path('credentials.json').exists():
    raise FileNotFoundError("❌ credentials.json not found")

# Validate API response structure
if 'data' not in response:
    raise ValueError("❌ Invalid Meta API response")

# Validate data before writing
if not rows:
    raise ValueError("❌ No data to write")
```

**Fail fast on errors**:
```python
# Don't silent fail - raise descriptive exceptions
if result.rowcount == 0:
    raise ValueError("❌ Failed to write to Sheets (0 rows affected)")
```

### Common Errors & Solutions

| Error | Cause | Solution |
|-------|-------|----------|
| `FileNotFoundError: credentials.json` | Service account not created | Follow setup steps 1-4 |
| `SpreadsheetNotFound` | Sheet not shared | Share sheet with service account email |
| `APIError: PERMISSION_DENIED` | Service account no access | Grant Editor permissions |
| `ValueError: Invalid response` | API call failed | Check access token, ad account ID |
| `KeyError: 'impressions'` | Missing required field | Validate Meta API response structure |

---

## Cost Analysis

| Component | Free Tier | Paid Tier | Our Usage | Cost |
|-----------|-----------|-----------|-----------|------|
| **Google Sheets API** | 300 read/write requests per 60s | Same | ~10/day | **$0** |
| **Meta Graph API** | Rate limits apply | Same | ~1/day | **$0** |
| **Scheduling** | | | | |
| - Local Cron | ∞ free | N/A | ✓ | **$0** |
| - GitHub Actions | 2000 min/month | $0.008/min | ~30 min/month | **$0** |
| - AWS Lambda | 1M requests/month | $0.20/1M | ~30/month | **$0.01** |
| **Total** | | | | **$0-0.01/month** |

---

## Maintenance

### Weekly
- Review error logs (if any failures)
- Verify data accuracy (spot-check rows)

### Monthly
- Update dependencies (`pip list --outdated`)
- Check API deprecations (Meta/Google)
- Review automation performance

### As Needed
- Add new metrics (extend parser + sheet columns)
- Adjust formatting (currency, percentages)
- Update access tokens (if expired)

---

## References

### Documentation
- **Architecture Decision**: `.claude/journals/architecture/2026-01-09-chose-gspread-python-over-apps-script-for-sheets-automation.md`
- **Validation Report**: `.claude/validations/2026-01-09-google-apps-script-required-for-automation.md`
- **CLAUDE.md Principles**:
  - #1: Defensive Programming
  - #4: Type System Integration Research
  - #13: Secret Management Discipline

### External Resources
- [gspread documentation](https://docs.gspread.org/)
- [Meta Graph API - Insights](https://developers.facebook.com/docs/marketing-api/insights)
- [Google Sheets API](https://developers.google.com/sheets/api)
- [Service Account Setup](https://cloud.google.com/iam/docs/creating-managing-service-accounts)

---

## Next Steps

- [ ] Install dependencies: `pip install gspread gspread-formatting google-auth`
- [ ] Create GCP Service Account and download `credentials.json`
- [ ] Share Google Sheet with service account email
- [ ] Test with mock data: `python meta_to_sheets.py`
- [ ] Integrate real Meta Graph API (replace mock data)
- [ ] Choose scheduling option (cron, Lambda, or GitHub Actions)
- [ ] Set up error notifications (email/Slack)
- [ ] Write unit tests for parsing logic
- [ ] Document for team handoff

---

## Questions?

- **Which approach should I use?** → Start with local cron (simplest), migrate to Lambda if needed
- **How do I get Meta access token?** → [Meta for Developers Tools Explorer](https://developers.facebook.com/tools/explorer/)
- **Why Decimal for currency?** → Prevents floating-point precision errors ($10.10 ≠ $10.099999)
- **Can I use this with other ad platforms?** → Yes! Create similar parsers for Google Ads, LinkedIn, etc.

---

**Version**: 1.0
**Date**: 2026-01-09
**Approach**: gspread + Python (not Apps Script)
