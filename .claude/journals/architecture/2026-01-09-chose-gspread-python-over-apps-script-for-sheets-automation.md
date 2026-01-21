---
title: Chose gspread + Python over Apps Script for Sheets automation
category: architecture
date: 2026-01-09
status: decided
related_adrs: []
tags: [google-sheets, automation, python, gspread, shopify, ad-metrics]
---

# Chose gspread + Python over Apps Script for Sheets automation

## Context

**What problem are we solving?**

Need to automate daily Shopify ad metrics updates to Google Sheets dashboard for e-commerce campaign tracking. The dashboard tracks conversion funnel (View Content → Add to Cart → Initiate Checkout → Purchase), ROAS, profitability, and daily ad spend across multiple campaigns.

**Why this decision matters**:

Initial assumption: "I thought I need 'Google App Script' to automation google sheet" - Validation proved this FALSE. Multiple automation approaches exist, each with different trade-offs for infrastructure, flexibility, and complexity. The choice impacts development workflow, maintenance overhead, integration capabilities, and future extensibility.

**Key requirements**:
- Fetch daily metrics from external sources (Shopify API, ad platforms)
- Calculate conversion funnel metrics (click-through rates, conversion rates)
- Write formatted data to Google Sheets
- Schedule daily execution (automatic updates)
- Handle complex calculations (ROAS, profit margins)
- Support future integrations (additional data sources)

## Options Considered

### Option 1: Google Apps Script (JavaScript, Server-Side)
**Pros**:
- No external infrastructure required (runs server-side in Google)
- Built-in time-based triggers (daily, hourly scheduling)
- Native Sheets integration (SpreadsheetApp API)
- No authentication setup (inherits sheet owner permissions)
- Free compute (no server costs)
- Simple for basic automation

**Cons**:
- Limited to JavaScript ecosystem (no pandas, numpy, etc.)
- Constrained execution environment (6-minute timeout, quotas)
- Difficult to integrate with external APIs (Shopify, ad platforms)
- No version control workflow (web-based editor)
- Limited testing capabilities (manual testing only)
- Harder to share logic across projects (copy-paste reuse)

**Trade-offs**:
- Zero infrastructure vs. limited ecosystem
- Built-in scheduling vs. limited execution time
- Native Sheets access vs. weak external integration

**Evaluation score**: 25/40
- Integration: 2/10 (external API calls complex)
- Flexibility: 5/10 (JavaScript only, constrained runtime)
- Data manipulation: 4/10 (no pandas equivalent)
- Deployment: 9/10 (trivial, web-based)
- Cost: 5/5 ($0)

### Option 2: gspread + Python (External Execution)
**Pros**:
- Full Python ecosystem (pandas, numpy, requests, etc.)
- Powerful data manipulation (pandas DataFrames)
- Easy integration with external APIs (Shopify, ads platforms)
- Version control friendly (git, code review)
- Flexible execution (local, AWS Lambda, GitHub Actions, Docker)
- Comprehensive testing (pytest, mocks, integration tests)
- Reusable across projects (pip installable)

**Cons**:
- Requires external infrastructure (server, Lambda, or scheduled GitHub Actions)
- Authentication setup needed (Service Account, credentials.json)
- Scheduling infrastructure required (cron, EventBridge, GitHub Actions)
- More setup complexity (dependencies, environment)

**Trade-offs**:
- Infrastructure requirement vs. unlimited flexibility
- Setup complexity vs. powerful ecosystem
- Manual scheduling vs. full control over execution

**Evaluation score**: 35/40
- Integration: 10/10 (native Python API clients)
- Flexibility: 9/10 (any Python code, any runtime)
- Data manipulation: 10/10 (pandas, numpy)
- Deployment: 4/10 (requires server/Lambda)
- Cost: 2/5 (Lambda ~$1-5/month, or GitHub Actions free tier)

### Option 3: pygsheets + Python (Alternative Python Library)
**Pros**:
- Similar to gspread (Python ecosystem, pandas integration)
- More Pythonic API design (object-oriented)
- Good documentation and examples

**Cons**:
- Less mature than gspread (fewer users, less battle-tested)
- Same infrastructure requirements as gspread
- Smaller community (fewer Stack Overflow answers)

**Trade-offs**:
- API elegance vs. community size
- Modern design vs. proven stability

**Evaluation score**: 32/40 (similar to gspread but less mature)

### Option 4: Direct Google Sheets API (google-api-python-client)
**Pros**:
- Official Google API client
- Most control over API calls
- Future-proof (first to get new features)

**Cons**:
- Low-level API (verbose boilerplate)
- Complex authentication setup
- No convenience methods (must construct requests manually)
- Steeper learning curve

**Trade-offs**:
- Complete control vs. development speed
- API stability vs. usability

**Evaluation score**: 28/40 (powerful but verbose)

## Decision

**What did we choose?**

**Option 2**: gspread + Python with pandas for data manipulation.

**Why this option?**

1. **External Data Integration**: Need to fetch from Shopify API and ad platforms - Python has native clients for all major APIs, making integration straightforward. Apps Script would require complex UrlFetchApp calls.

2. **Complex Calculations**: Conversion funnel math (CTR, CVR, ROAS) is easier with pandas DataFrames than JavaScript arrays. Example:
   ```python
   df['CVR'] = df['purchases'] / df['add_to_cart']  # vectorized
   df['ROAS'] = df['revenue'] / df['ad_spend']
   ```

3. **Version Control**: Python scripts in git enable code review, branching, rollback. Apps Script web editor makes collaboration difficult.

4. **Testing**: pytest allows unit tests for calculations, mocked API tests, integration tests. Apps Script has no testing framework.

5. **Scheduling Flexibility**: Can run on local cron, AWS Lambda (EventBridge), GitHub Actions, or Docker. Apps Script triggers are limited to Google's quotas.

6. **Future Extensibility**: Python ecosystem supports ML models, advanced analytics, database connections, message queues. Apps Script is constrained to Google Workspace.

7. **Cost**: Both are $0 if using GitHub Actions free tier or existing server. Lambda would be ~$1-5/month for daily execution.

**Code pattern**:
```python
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd

# Authenticate
creds = Credentials.from_service_account_file('credentials.json')
client = gspread.authorize(creds)

# Fetch external data (Shopify, ad platforms)
daily_metrics = fetch_shopify_metrics()  # External API
ad_data = fetch_ad_platform_data()      # External API

# Calculate funnel metrics (pandas)
df = pd.DataFrame(daily_metrics)
df['CVR'] = df['purchases'] / df['add_to_cart']
df['ROAS'] = df['revenue'] / df['ad_spend']

# Write to Sheets
sheet = client.open("Ad Metrics Dashboard").sheet1
sheet.append_row(df.iloc[0].tolist())

# Format cells
sheet.format('B:B', {"numberFormat": {"type": "CURRENCY"}})
```

**Validation reference**: `.claude/validations/2026-01-09-google-apps-script-required-for-automation.md` - Validated that Apps Script is NOT required (FALSE assumption).

## Consequences

**Positive**:
- Full Python ecosystem available (pandas, numpy, requests, pytest)
- Easy integration with Shopify API and ad platforms (native Python clients)
- Version control workflow (git commits, code review, branches)
- Comprehensive testing (unit, integration, mocked API tests)
- Flexible execution (can run anywhere: local, Lambda, GitHub Actions)
- Reusable code (can package as library, share across projects)
- Better debugging (local development, stack traces, logging)

**Negative**:
- Infrastructure required (server/Lambda/GitHub Actions for scheduling)
- Authentication setup needed (GCP project, Service Account, credentials.json)
- Initial setup complexity (dependencies, environment, scheduling)
- Not as "instant" as Apps Script (requires deployment workflow)

**Risks**:
- **Google API rate limits**: [Low likelihood] - [Medium impact] - **Mitigation**: Daily updates well within free tier quota (100 requests/100 seconds). Cache data locally if needed.
- **Authentication token expiration**: [Low likelihood] - [High impact] - **Mitigation**: Service Account tokens don't expire. Store credentials.json securely (AWS Secrets Manager, GitHub Secrets).
- **Infrastructure costs**: [Medium likelihood] - [Low impact] - **Mitigation**: GitHub Actions free tier (2000 minutes/month) sufficient for daily 1-minute jobs. Alternative: local cron ($0).
- **Dependency maintenance**: [High likelihood] - [Low impact] - **Mitigation**: Pin versions in requirements.txt, use Dependabot for updates.

## Next Steps

**Immediate (Setup)**:
- [ ] Create GCP project for Google Sheets API access
- [ ] Enable Google Sheets API in GCP Console
- [ ] Create Service Account and download credentials.json
- [ ] Share target Google Sheet with Service Account email
- [ ] Install Python libraries: `pip install gspread gspread-dataframe gspread-formatting pandas`

**Implementation (AdMetricsTracker)**:
- [ ] Implement AdMetricsTracker class (authentication, header setup, formatting)
- [ ] Create Shopify API integration (fetch daily metrics)
- [ ] Create ad platform API integration (fetch campaign data)
- [ ] Implement conversion funnel calculations (CTR, CVR, ROAS)
- [ ] Add data validation (defensive checks, fail-fast on missing data)
- [ ] Write unit tests (calculation logic, data transformations)
- [ ] Write integration tests (mock API responses, verify sheet updates)

**Scheduling (Automation)**:
- [ ] Choose execution platform (local cron vs Lambda vs GitHub Actions)
- [ ] Set up daily schedule (7:00 AM Bangkok time recommended)
- [ ] Configure error notifications (email/Slack on failure)
- [ ] Add retry logic (handle transient API failures)
- [ ] Monitor execution logs (CloudWatch or GitHub Actions logs)

**Security**:
- [ ] Store credentials.json securely (not in git)
- [ ] Use environment variables for sensitive config
- [ ] Restrict Service Account permissions (Sheets API only)
- [ ] Enable GCP audit logs (track API access)

**Documentation**:
- [ ] Document setup instructions (GCP, Service Account, dependencies)
- [ ] Create troubleshooting guide (common errors, solutions)
- [ ] Add example usage (daily_update.py script)
- [ ] Document scheduling options (cron, Lambda, GitHub Actions)

---

## References

**Validation**:
- `.claude/validations/2026-01-09-google-apps-script-required-for-automation.md` - Comprehensive validation showing Apps Script is NOT required (FALSE assumption)

**Exploration**:
- `/explore` investigation (agent ID: a91fa21) - Evaluated 8 automation approaches, scored gspread 35/40
- AdMetricsTracker class example (200+ lines) - Complete implementation reference

**External documentation**:
- [gspread documentation](https://docs.gspread.org/) - Official Python library docs
- [Google Sheets API](https://developers.google.com/sheets/api) - REST API reference
- [gspread-dataframe](https://github.com/robin900/gspread-dataframe) - pandas integration
- [gspread-formatting](https://github.com/robin900/gspread-formatting) - Cell formatting

**Data source**:
- [Shopify ad metrics dashboard](https://docs.google.com/spreadsheets/d/1DQz9CZ9KtmN_lS-WBnOiLpZI93YBRYBFNX5fP3pKAUo/edit?gid=1615329791#gid=1615329791) - Target sheet structure

**Related principles**:
- CLAUDE.md Principle #1 (Defensive Programming) - Validate API responses, fail fast on missing data
- CLAUDE.md Principle #4 (Type System Integration Research) - Research Shopify/ad platform APIs before integration
- CLAUDE.md Principle #13 (Secret Management Discipline) - Store credentials.json securely (not in git)

**Cost comparison**:
- gspread + Python: $0 (GitHub Actions free tier) or $1-5/month (Lambda)
- Google Apps Script: $0 (Google servers)
- Zapier/Make: $20-100/month (SaaS pricing)
