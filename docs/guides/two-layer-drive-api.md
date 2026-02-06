# Two-Layer Drive API Implementation

This document describes the Python API created for Google Drive archival following the Two-Layer Architecture pattern (Principle N13).

## Architecture

```
n8n (Orchestration Layer)       Python (Logic Layer)
┌─────────────────────────┐     ┌─────────────────────────┐
│ WF-07 E2E Pipeline      │     │ src/api/main.py         │
│   │                     │     │   │                     │
│   ▼                     │     │   ▼                     │
│ WF-09 Archive           │────▶│ POST /drive/archive     │
│   (HTTP Request)        │     │   │                     │
│                         │     │   ▼                     │
└─────────────────────────┘     │ GoogleDriveClient       │
                                │ GoogleSheetsClient      │
                                └─────────────────────────┘
```

## Files Created

| File | Purpose |
|------|---------|
| `src/api/main.py` | FastAPI server with CORS for n8n |
| `src/drive/api.py` | Drive archival endpoint (`POST /drive/archive`) |
| `src/drive/sheets_client.py` | Google Sheets API client |

## API Endpoints

### POST /drive/archive

Archive a client fulfillment to Google Drive.

**Request:**
```json
{
  "client_name": "Acme Corp",
  "service_type": "WEB_B2B",
  "fulfillment_name": "Fulfillment 2026-02-01",
  "deliverables": [
    {
      "name": "Landing Page",
      "type": "Website",
      "url": "https://example.vercel.app",
      "status": "Completed"
    }
  ]
}
```

**Response:**
```json
{
  "success": true,
  "client_name": "Acme Corp",
  "client_folder_id": "...",
  "client_folder_url": "https://drive.google.com/drive/folders/...",
  "fulfillment_folder_id": "...",
  "fulfillment_folder_url": "https://drive.google.com/drive/folders/...",
  "spreadsheet_id": "...",
  "spreadsheet_url": "https://docs.google.com/spreadsheets/d/...",
  "subfolders_created": {}
}
```

### GET /drive/health

Check Drive and Sheets API connectivity.

## Environment Variables

```bash
# Service Account credentials (one of these required)
GOOGLE_SERVICE_CREDENTIALS_FILE=/path/to/service-account.json
# OR
GOOGLE_SERVICE_ACCOUNT_JSON={"type":"service_account",...}

# Parent folder ID (required)
GOOGLE_DRIVE_PARENT_FOLDER_ID=1x64oYnQURQRiXI1XoU5zZQWW9HfmLIWF
```

## Running the API

### Local Development

```bash
# Install dependencies
pip install fastapi uvicorn google-api-python-client google-auth

# Run the server
uvicorn src.api.main:app --reload --port 8000

# Test health endpoint
curl http://localhost:8000/drive/health
```

### With ngrok (for n8n Cloud testing)

```bash
# Start server
uvicorn src.api.main:app --port 8000

# In another terminal, start ngrok
ngrok http 8000

# Use the ngrok URL in n8n: https://xxxx.ngrok.io/drive/archive
```

## Simplifying WF-09

Once the Python API is deployed, WF-09 can be simplified from 18 nodes to 3:

**Current WF-09 (18 nodes):**
- Execute Workflow Trigger
- Prepare Archive Data
- Search Root Folder
- Check Root Exists
- Set Root ID (Existing/New)
- Create Root Folder
- Search Client Folder
- Check Client Exists
- Set Client ID (Existing/New)
- Create Client Folder
- Create Fulfillment Folder
- Create Deliverables Sheet
- Move Sheet to Folder
- Add Header Row
- Add Data Rows
- Return Archive Result

**Simplified WF-09 (3 nodes):**
```
Execute Workflow Trigger → Call Python API → Return Result
```

**Node configuration for simplified version:**
```javascript
// HTTP Request node to Python API
{
  "method": "POST",
  "url": "https://your-api-host/drive/archive",
  "body": {
    "client_name": "={{ $json.client_name }}",
    "service_type": "NEW_BUSINESS",
    "deliverables": "={{ $json.deliverables }}"
  }
}
```

## Authentication Notes

**Current WF-09**: Uses OAuth2 (`googleSheetsOAuth2Api` credential)
- Pros: Already configured in n8n, user-level access
- Cons: 18 nodes, complex error handling

**Python API**: Uses Service Account
- Pros: Server-to-server auth, simpler workflow
- Cons: Requires deployment, folder sharing with service account

## Deployment Options

1. **Railway** - Simple Python hosting with auto-deploy from GitHub
2. **Render** - Free tier available for low-traffic APIs
3. **Fly.io** - Edge deployment with global low latency
4. **AWS Lambda** - Serverless with API Gateway

## Migration Path

1. Deploy Python API to chosen platform
2. Update WF-09 to call Python API
3. Remove OAuth2 HTTP nodes
4. Test E2E via WF-07
5. Archive old WF-09 version

## Related Documentation

- [N13: Orchestration-Logic Separation](/.claude/principles/n8n-workflow-principles.md)
- [Two-Layer Architecture Skill](/.claude/skills/two-layer-n8n-architecture/)
- [Google Drive Client](src/drive/drive_client.py)
