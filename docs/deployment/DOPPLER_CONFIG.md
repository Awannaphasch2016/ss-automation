# Doppler Configuration Guide - ss-automation

## Project Identity

**Doppler Project**: `ss-automation` (ONLY this project, no other projects)

**Purpose**: Meta Ads → Google Sheets automation

**Codebase**: `/home/anak/dev/ss-automation`

---

## Overview

Doppler serves as the **environment isolation container** - holding ALL environment-specific configuration (not just secrets). Each environment (local/dev/stg/prd) is an isolated container with its complete configuration set.

**Key Principle**: Doppler holds anything that differs between environments, whether sensitive or not. This ensures environment isolation and prevents cross-environment contamination. See [Principle #23: Configuration Variation Axis](../../.claude/CLAUDE.md) (Tier-0 Core).

**Environments**:
- `dev` - Development environment (currently active)
- Additional environments TBD as project evolves

---

## Required Credentials

The `ss-automation` project requires these credential categories:

### 1. OpenRouter API (AI/LLM)
```
OPENROUTER_API_KEY=sk-or-v1-...
```

### 2. Unipile API (LinkedIn Integration)
```
UNIPILE_API_KEY=...
UNIPILE_API_URL=https://api.unipile.com/v1
```

### 3. HubSpot CRM (Primary Contact Storage)
```
HUBSPOT_ACCESS_TOKEN=...
HUBSPOT_API_URL=https://api.hubapi.com
```

### 4. Google Sheets API (Fallback Contact Storage)
```
GOOGLE_SERVICE_CREDENTIALS_FILE=/absolute/path/to/service-account.json
GOOGLE_SHEET_ID=...
```

### 5. Slack API (Review UI)
```
SLACK_BOT_TOKEN=xoxb-...
SLACK_SIGNING_SECRET=...
SLACK_REVIEW_CHANNEL_ID=...
```

### 6. Database (Optional - for future state tracking)
```
DATABASE_URL=postgresql://...  # or sqlite:///linkedin_automation.db
```

---

## Doppler Constraints

### 1. Single Project Standard

**This codebase ONLY uses**: `doppler --project ss-automation`

**Never reference**:
- ❌ `rag-chatbot-worktree` (different project, different codebase)
- ❌ `dr-daily-report` (different project, different codebase)
- ✅ `ss-automation` (THIS project)

### 2. Validate Secrets at Startup

**Constraint**: Application must validate required secrets at startup, not on first use.

**Anti-pattern** (❌):
```python
def send_message():
    api_key = os.getenv("UNIPILE_API_KEY")
    if not api_key:
        raise ValueError("Missing API key")  # Fails at runtime
```

**Best practice** (✅):
```python
# At application startup
REQUIRED_SECRETS = ["UNIPILE_API_KEY", "OPENROUTER_API_KEY", "HUBSPOT_ACCESS_TOKEN"]
missing = [s for s in REQUIRED_SECRETS if not os.getenv(s)]
if missing:
    raise ValueError(f"Missing required secrets: {missing}")  # Fails immediately
```

**Why**: Fail-fast principle - catch missing secrets before processing user requests.

---

## Google Service Account Setup

### File-Based Authentication (Recommended)

**Why file-based**:
- Single JSON file contains all credentials
- Easier to rotate
- Standard Google Cloud pattern
- No need to split into individual env vars

**Setup**:

1. **Obtain service account JSON** from Google Cloud Console

2. **Store in project root**:
   ```bash
   # Example: kpii-483508-f1468dfb58f4.json
   cp /path/to/service-account.json /home/anak/dev/ss-automation/
   ```

3. **Add to Doppler**:
   ```bash
   doppler secrets set GOOGLE_SERVICE_CREDENTIALS_FILE \
     "/home/anak/dev/ss-automation/kpii-483508-f1468dfb58f4.json" \
     --project ss-automation \
     --config dev
   ```

4. **Verify**:
   ```bash
   doppler secrets get GOOGLE_SERVICE_CREDENTIALS_FILE \
     --project ss-automation \
     --config dev
   ```

**Anti-pattern** (❌ Don't use):
```bash
# DO NOT use split environment variables
GOOGLE_DRIVE_API_TYPE=service_account
GOOGLE_DRIVE_API_PROJECT_ID=...
GOOGLE_DRIVE_API_PRIVATE_KEY_ID=...
GOOGLE_DRIVE_API_PRIVATE_KEY=...
GOOGLE_DRIVE_API_CLIENT_EMAIL=...
GOOGLE_DRIVE_API_CLIENT_ID=...
# (Too many variables, harder to manage)
```

---

## Setup Workflows

### New Developer Onboarding

**Goal**: Set up local Doppler config for new developer

**Steps**:

1. **Install Doppler CLI**:
   ```bash
   # macOS
   brew install doppler

   # Linux
   curl -sLf https://cli.doppler.com/install.sh | sh
   ```

2. **Login to Doppler**:
   ```bash
   doppler login
   ```

3. **Configure project directory**:
   ```bash
   cd /home/anak/dev/ss-automation
   doppler setup --project ss-automation --config dev
   ```

4. **Verify secrets**:
   ```bash
   doppler run -- env | grep -E "OPENROUTER_API_KEY|UNIPILE_API_KEY|HUBSPOT_ACCESS_TOKEN"
   # Should show all required credentials
   ```

5. **Test with application**:
   ```bash
   doppler run -- python meta_to_sheets.py
   ```

---

## Common Operations

### View All Secrets
```bash
doppler secrets --project ss-automation --config dev
```

### Get Single Secret
```bash
doppler secrets get OPENROUTER_API_KEY --project ss-automation --config dev
```

### Set Secret
```bash
doppler secrets set OPENROUTER_API_KEY sk-or-v1-... \
  --project ss-automation \
  --config dev
```

### Delete Secret
```bash
doppler secrets delete OLD_SECRET_NAME \
  --project ss-automation \
  --config dev
```

### Run Command with Secrets
```bash
doppler run --project ss-automation --config dev -- python meta_to_sheets.py
```

---

## Migration Notes

### From Split Google Env Vars to File Path

**Old pattern** (removed from Doppler):
```bash
GOOGLE_DRIVE_API_TYPE
GOOGLE_DRIVE_API_PROJECT_ID
GOOGLE_DRIVE_API_PRIVATE_KEY_ID
GOOGLE_DRIVE_API_PRIVATE_KEY
GOOGLE_DRIVE_API_CLIENT_EMAIL
GOOGLE_DRIVE_API_CLIENT_ID
# ... (11+ variables total)
```

**New pattern** (current):
```bash
GOOGLE_SERVICE_CREDENTIALS_FILE=/home/anak/dev/ss-automation/kpii-483508-f1468dfb58f4.json
```

**Code updates required**:
- `src/sheets/tracking_client.py` - Update to use file path
- `src/drive/drive_client.py` - Update to use file path

---

## Troubleshooting

### "Missing required secrets" error

**Symptom**: Application fails at startup with `ValueError: Missing required secrets: [...]`

**Cause**: Doppler not properly configured or secrets not set

**Fix**:
1. Verify Doppler setup:
   ```bash
   cat .doppler/.doppler.yaml
   # Should show: project: ss-automation, config: dev
   ```

2. Verify secrets exist:
   ```bash
   doppler secrets --project ss-automation --config dev
   ```

3. Set missing secrets:
   ```bash
   doppler secrets set SECRET_NAME value --project ss-automation --config dev
   ```

### "Command not found: doppler"

**Symptom**: `doppler: command not found`

**Fix**:
```bash
# macOS
brew install doppler

# Linux
curl -sLf https://cli.doppler.com/install.sh | sh
```

### Wrong project referenced

**Symptom**: Errors mention `rag-chatbot-worktree` or `dr-daily-report`

**Cause**: Outdated documentation or incorrect Doppler setup

**Fix**:
1. Re-run setup:
   ```bash
   cd /home/anak/dev/ss-automation
   doppler setup --project ss-automation --config dev
   ```

2. Verify:
   ```bash
   cat .doppler/.doppler.yaml
   # Must show: ss-automation (NOT other projects)
   ```

---

## Security Best Practices

### 1. Never Commit Secrets
- ❌ Don't commit `.env` files with secrets
- ❌ Don't hardcode API keys in code
- ✅ Always use Doppler for secrets
- ✅ Add `.env` to `.gitignore`

### 2. Rotate Credentials Regularly
- Rotate API keys every 90 days
- Rotate service account keys every 180 days
- Use Doppler audit log to track changes

### 3. Use Least Privilege
- Grant minimum required scopes for API tokens
- Use separate service accounts per environment (when available)
- Regularly audit permissions

---

## Related Documentation

- [CLAUDE.md](../../.claude/CLAUDE.md) - Principle #23: Configuration Variation Axis
- [PROJECT_CONVENTIONS.md](../PROJECT_CONVENTIONS.md) - Project structure
- [README.md](../../README.md) - Getting started

---

**Last Updated**: 2026-01-19
**Project**: ss-automation (Meta Ads → Google Sheets automation)
**Doppler Project**: `ss-automation` ONLY
