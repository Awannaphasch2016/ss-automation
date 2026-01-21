# Google Sheets API Setup Guide

Complete step-by-step guide to set up Google Service Account credentials for automated Google Sheets access.

**Time required**: ~10 minutes
**Cost**: $0 (completely free)

---

## Overview

We need to create a **Service Account** - a special type of Google account designed for automated access (not human users). Think of it as a "robot user" that can read/write your Google Sheets.

**Why Service Account?**
- No OAuth browser popup required
- No user login needed
- Works in automated scripts (cron, Lambda)
- Simple authentication with JSON file

---

## Step 1: Create Google Cloud Project

### 1.1 Go to Google Cloud Console

Open: https://console.cloud.google.com/

**Sign in** with your Google account (any Gmail account works)

### 1.2 Create New Project

1. Click project dropdown (top left, next to "Google Cloud")
2. Click **"NEW PROJECT"**
3. Enter project details:
   - **Project name**: `meta-ads-automation` (or any name you like)
   - **Location**: Leave as "No organization"
4. Click **"CREATE"**

⏱️ Wait 30 seconds for project creation

### 1.3 Select Your Project

1. Click project dropdown again
2. Select your newly created project (`meta-ads-automation`)
3. Verify project name shows in top bar

✅ **Checkpoint**: You should see your project name in the top navigation bar

---

## Step 2: Enable Google Sheets API

### 2.1 Open APIs & Services

1. Click hamburger menu (☰) top left
2. Navigate to: **APIs & Services** → **Library**
3. Or use direct link: https://console.cloud.google.com/apis/library

### 2.2 Enable Google Sheets API

1. Search bar: Type **"Google Sheets API"**
2. Click on **"Google Sheets API"** result
3. Click blue **"ENABLE"** button
4. Wait for confirmation (2-3 seconds)

### 2.3 Enable Google Drive API (Optional but Recommended)

1. Go back to API Library: https://console.cloud.google.com/apis/library
2. Search: **"Google Drive API"**
3. Click result
4. Click **"ENABLE"**

**Why Drive API?** Allows listing sheets, creating new sheets programmatically (not required for basic writing)

✅ **Checkpoint**: Go to **APIs & Services** → **Enabled APIs & services** - you should see both APIs listed

---

## Step 3: Create Service Account

### 3.1 Navigate to Service Accounts

1. Click hamburger menu (☰)
2. Go to: **IAM & Admin** → **Service Accounts**
3. Or use direct link: https://console.cloud.google.com/iam-admin/serviceaccounts

### 3.2 Create Service Account

1. Click **"+ CREATE SERVICE ACCOUNT"** (top of page)

2. **Step 1 - Service account details**:
   - **Service account name**: `meta-ads-sheets-writer`
   - **Service account ID**: (auto-filled, e.g., `meta-ads-sheets-writer`)
   - **Description**: `Writes Meta ad metrics to Google Sheets daily`
   - Click **"CREATE AND CONTINUE"**

3. **Step 2 - Grant this service account access to project**:
   - **Role**: Leave empty (we'll grant permissions at sheet level)
   - Click **"CONTINUE"**

4. **Step 3 - Grant users access to this service account**:
   - Leave empty
   - Click **"DONE"**

✅ **Checkpoint**: You should see your service account in the list

### 3.3 Copy Service Account Email

**IMPORTANT**: You'll need this email in Step 4!

1. Find your service account in the list
2. Look at the **Email** column
3. Copy the email (looks like): `meta-ads-sheets-writer@meta-ads-automation-123456.iam.gserviceaccount.com`

**Save this email somewhere** - you'll need it to share your Google Sheet

---

## Step 4: Create and Download Credentials Key

### 4.1 Open Service Account Details

1. Click on your service account name (from the list)
2. You'll see tabs: DETAILS, PERMISSIONS, KEYS, etc.

### 4.2 Create New Key

1. Click **"KEYS"** tab
2. Click **"ADD KEY"** dropdown
3. Select **"Create new key"**

4. Key type dialog appears:
   - Select **"JSON"** (should be default)
   - Click **"CREATE"**

5. **Key downloaded automatically** as `meta-ads-automation-123456-a1b2c3d4e5f6.json`
   - Browser will download the file immediately
   - Check your Downloads folder

### 4.3 Move and Rename Key File

```bash
# Move to project directory
cd /home/anak/dev/ss-automation

# Move downloaded file here and rename
mv ~/Downloads/meta-ads-automation-*.json ./credentials.json

# Verify file exists
ls -la credentials.json

# Verify it's valid JSON
python3 -c "import json; json.load(open('credentials.json')); print('✅ Valid JSON')"
```

### 4.4 Secure Credentials File

```bash
# Set restrictive permissions (only you can read)
chmod 600 credentials.json

# Verify it's gitignored
git status  # Should NOT show credentials.json

# If it shows up, verify .gitignore
cat .gitignore | grep credentials.json
```

⚠️ **NEVER commit credentials.json to git** - it's like a password for your Google account!

✅ **Checkpoint**: You should have `credentials.json` in your project root with 600 permissions

---

## Step 5: Share Google Sheet with Service Account

### 5.1 Open Your Google Sheet

Open the Google Sheet you want to automate:
https://docs.google.com/spreadsheets/d/1DQz9CZ9KtmN_lS-WBnOiLpZI93YBRYBFNX5fP3pKAUo/edit

(Or create a new test sheet)

### 5.2 Share Sheet

1. Click **"Share"** button (top right)
2. In the "Add people and groups" field:
   - Paste your **service account email** (from Step 3.3)
   - Example: `meta-ads-sheets-writer@meta-ads-automation-123456.iam.gserviceaccount.com`
3. Permission level: **Editor** (required for writing)
4. **UNCHECK** "Notify people" (it's a robot, not a human!)
5. Click **"Share"** or **"Send"**

✅ **Checkpoint**: Service account email should appear in the "People with access" list

---

## Step 6: Test Connection

### 6.1 Install Dependencies

```bash
cd /home/anak/dev/ss-automation

# Install required packages
pip install gspread google-auth
```

### 6.2 Run Test Script

I'll create a test script for you:

```bash
python test_credentials.py
```

Expected output:
```
🔐 Testing Google Sheets credentials...
✅ Credentials file found
✅ JSON format valid
✅ Service account email: meta-ads-sheets-writer@...
✅ Successfully authenticated with Google
✅ Connection test PASSED
```

If you see errors, see **Troubleshooting** section below.

---

## Troubleshooting

### Error: `FileNotFoundError: credentials.json`

**Cause**: Credentials file not in project directory

**Solution**:
```bash
# Check current directory
pwd

# List files
ls -la credentials.json

# Should be in: /home/anak/dev/ss-automation/credentials.json
```

### Error: `json.decoder.JSONDecodeError`

**Cause**: Credentials file is corrupted or incomplete

**Solution**:
1. Delete `credentials.json`
2. Go back to Step 4.2 and download key again
3. Make sure download completed (check file size > 2 KB)

### Error: `gspread.exceptions.APIError: PERMISSION_DENIED`

**Cause**: Sheet not shared with service account

**Solution**:
1. Open your Google Sheet
2. Click "Share" button
3. Verify service account email is in "People with access"
4. Verify permission level is **"Editor"** (not Viewer)

### Error: `gspread.exceptions.SpreadsheetNotFound`

**Cause**: Sheet name doesn't match or sheet doesn't exist

**Solution**:
```python
# Check exact sheet name
# In meta_to_sheets.py, line ~250:
writer = MetaAdsSheetWriter(
    credentials_path='credentials.json',
    sheet_name='EXACT_NAME_HERE'  # ← Must match exactly (case-sensitive)
)
```

### Error: `DefaultCredentialsError: Could not automatically determine credentials`

**Cause**: Using wrong authentication method

**Solution**: Make sure you're using Service Account (not OAuth):
```python
from google.oauth2.service_account import Credentials

creds = Credentials.from_service_account_file('credentials.json')
client = gspread.authorize(creds)
```

---

## What's in credentials.json?

**Example structure** (with fake values):
```json
{
  "type": "service_account",
  "project_id": "meta-ads-automation-123456",
  "private_key_id": "a1b2c3d4e5f6...",
  "private_key": "-----BEGIN PRIVATE KEY-----\nMIIEvgIBADANBgk...\n-----END PRIVATE KEY-----\n",
  "client_email": "meta-ads-sheets-writer@meta-ads-automation-123456.iam.gserviceaccount.com",
  "client_id": "123456789012345678901",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token",
  "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
  "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/..."
}
```

**Security note**: The `private_key` field is your authentication secret - treat it like a password!

---

## Security Best Practices

### ✅ Do:
- Keep `credentials.json` in `.gitignore`
- Set file permissions to `600` (owner read-only)
- Use separate service accounts for dev/production
- Rotate keys every 90 days (create new, delete old)
- Only share sheets with service accounts that need access

### ❌ Don't:
- Commit `credentials.json` to git (even private repos)
- Share credentials file via email/Slack
- Use same service account across unrelated projects
- Give service account more permissions than needed
- Store credentials in public places (Dropbox, Google Drive)

---

## Multiple Sheets / Multiple Projects

### Same Service Account, Multiple Sheets

**Simple**: Just share each sheet with the same service account email

```python
# Sheet 1
sheet1 = client.open("Ad Metrics Dashboard")

# Sheet 2
sheet2 = client.open("Campaign Performance")

# Sheet 3 (same credentials)
sheet3 = client.open("Weekly Reports")
```

### Different Projects, Different Service Accounts

**Recommended**: Create separate service accounts for unrelated projects

```bash
# Project 1: Meta Ads
credentials-meta-ads.json

# Project 2: Google Ads
credentials-google-ads.json

# Project 3: Internal Reports
credentials-internal-reports.json
```

---

## Key Rotation (Every 90 Days)

**Why rotate?** Security best practice - limits damage if key is leaked

**Steps**:
1. Go to Service Accounts: https://console.cloud.google.com/iam-admin/serviceaccounts
2. Click on your service account
3. Click **KEYS** tab
4. Click **ADD KEY** → **Create new key** → **JSON**
5. Download new key → Replace `credentials.json`
6. Test with: `python test_credentials.py`
7. Delete old key (click ⋮ menu → Delete)

---

## Cost

**Everything is FREE**:
- Google Cloud project: $0
- Google Sheets API: $0 (60 requests per minute)
- Google Drive API: $0
- Service Account: $0
- Key creation: $0

**Quota limits** (free tier):
- Read requests: 300 per 60 seconds per user
- Write requests: 300 per 60 seconds per user

**Our usage**: ~10 API calls/day = well within free tier

---

## Next Steps

Once credentials are set up:

1. **Test with mock data**:
   ```bash
   python meta_to_sheets.py
   ```

2. **Verify sheet updated**:
   - Open your Google Sheet
   - Check for new rows with Meta ads data

3. **Set up Meta API integration**:
   - Get Meta access token
   - Replace mock data with real API calls

4. **Schedule automation**:
   - Choose: cron, Lambda, or GitHub Actions
   - Set up daily execution

---

## Reference

**Official documentation**:
- [Service Accounts Overview](https://cloud.google.com/iam/docs/service-accounts)
- [Google Sheets API Quickstart](https://developers.google.com/sheets/api/quickstart/python)
- [gspread Authentication](https://docs.gspread.org/en/latest/oauth2.html#service-account)

**Security**:
- [Best practices for managing service account keys](https://cloud.google.com/iam/docs/best-practices-for-managing-service-account-keys)

---

## Summary Checklist

- [ ] Created Google Cloud project
- [ ] Enabled Google Sheets API
- [ ] Enabled Google Drive API (optional)
- [ ] Created Service Account
- [ ] Copied service account email
- [ ] Downloaded credentials key (JSON)
- [ ] Moved key to `credentials.json`
- [ ] Set file permissions (`chmod 600`)
- [ ] Verified file is gitignored
- [ ] Shared Google Sheet with service account email
- [ ] Granted "Editor" permissions
- [ ] Installed gspread: `pip install gspread google-auth`
- [ ] Ran test script: `python test_credentials.py`
- [ ] Verified connection successful

---

**Need help?** Check the Troubleshooting section or refer to the official documentation links above.
