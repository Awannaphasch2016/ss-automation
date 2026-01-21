# Slack Button Integration - Setup Guide

## What Was Implemented

✅ **Complete Slack → LinkedIn Integration**:
- Slack sends draft review notifications with Approve/Reject/Edit buttons
- When you click "Approve" in Slack, message is automatically sent to LinkedIn
- Full end-to-end flow: Notification → Button Click → Message Send

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     COMPLETE FLOW                            │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. Draft Generated (ReviewSystem)                          │
│         ↓                                                    │
│  2. Notification Sent to Slack (SlackReviewNotifier)        │
│         ↓                                                    │
│  3. User Clicks "Approve" Button in Slack                   │
│         ↓                                                    │
│  4. Slack POSTs to /slack/interactions                      │
│         ↓                                                    │
│  5. Handler Parses Payload (slack_handler.py)               │
│         ↓                                                    │
│  6. ReviewSystem.approve_draft() Called                     │
│         ↓                                                    │
│  7. _send_approved_draft() Invoked                          │
│         ↓                                                    │
│  8. UnipileClient.send_message() Sends to LinkedIn          │
│         ↓                                                    │
│  9. ✅ Message Appears in LinkedIn Chat!                    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Files Created/Modified

### New Files

1. **`src/linkedin/slack_handler.py`** (400+ lines)
   - `/slack/interactions` endpoint
   - Parses Slack button click payloads
   - Handles Approve/Reject/Edit actions
   - Integrates with ReviewSystem

2. **`test_slack_button_integration.py`** (400+ lines)
   - End-to-end integration test
   - Simulates Slack button clicks
   - Verifies message sending
   - All tests passing ✅

3. **`SLACK_BUTTON_SETUP.md`** (this file)
   - Setup instructions
   - Architecture documentation

### Modified Files

1. **`src/linkedin/schemas.py`**
   - Added `DraftStatus` enum (PENDING/APPROVED/SENT/REJECTED)
   - Added `status` and `sent_at` fields to Draft model

2. **`src/linkedin/review_system.py`**
   - Added `unipile_client` parameter to `__init__`
   - Added `_drafts` dict to store draft objects
   - Added `_send_approved_draft()` method (50+ lines)
   - Modified `approve_draft()` to trigger sending

## Testing Status

✅ **All Tests Passing**:

```bash
# Test 1: Approval → Sending Logic
python3 test_approval_sending.py
# Result: ✅ 2 messages sent after 2 approvals

# Test 2: Slack Button Click → LinkedIn Send
python3 test_slack_button_integration.py
# Result: ✅ Message sent after simulated button click
```

**Test Coverage**:
- ✅ Draft generation
- ✅ Review submission
- ✅ Slack button payload parsing
- ✅ Approve button → message sent
- ✅ Reject button → no message sent
- ✅ Edited content handling
- ✅ Error handling

## How to Enable Real Slack Buttons

### Prerequisites

- Slack workspace with admin access
- Slack app created (or use existing app)
- API server accessible from internet

### Step 1: Deploy API to Public URL

**Option A: Local Testing with ngrok** (Recommended for testing):

```bash
# 1. Install ngrok
brew install ngrok  # macOS
# or download from: https://ngrok.com/download

# 2. Start your API server
uvicorn src.linkedin.slack_handler:app --host 0.0.0.0 --port 8000

# 3. In another terminal, start ngrok
ngrok http 8000

# 4. Copy the HTTPS URL shown (e.g., https://abc123.ngrok.io)
# This is your public URL!
```

**Option B: Deploy to Production**:

```bash
# Deploy to Railway (recommended)
railway up

# Or deploy to Heroku
git push heroku main

# Or deploy to Render
# Use web interface to deploy

# Get your deployment URL (e.g., https://your-app.railway.app)
```

### Step 2: Configure Slack App

1. **Go to Slack App Settings**:
   - Visit: https://api.slack.com/apps
   - Select your app (or create new app)

2. **Enable Interactivity**:
   - Click "Interactivity & Shortcuts" in left sidebar
   - Toggle "Interactivity" to ON
   - Set Request URL: `https://your-url.com/slack/interactions`
     - For ngrok: `https://abc123.ngrok.io/slack/interactions`
     - For production: `https://your-api.com/slack/interactions`

3. **Click "Save Changes"**

4. **Test the URL** (optional):
   - Slack will send a test POST request
   - Should see "Verified" checkmark

### Step 3: Configure ReviewSystem with Real UnipileClient

**In your main application code**:

```python
from src.linkedin.unipile_client import UnipileClient
from src.linkedin.review_system import ReviewSystem, ReviewSystemConfig
from src.linkedin.slack_handler import setup_slack_routes
from fastapi import FastAPI

# Create FastAPI app
app = FastAPI()

# Initialize UnipileClient (with real credentials)
unipile_client = UnipileClient()  # Uses UNIPILE_API_KEY from env

# Create ReviewSystem
config = ReviewSystemConfig(
    require_human_review=True,
    auto_approve_low_risk=False,
    review_channel="slack",
    slack_webhook_url=os.getenv("SLACK_WEBHOOK_URL"),
    slack_channel_id=os.getenv("SLACK_CHANNEL_ID"),
    review_timeout_hours=24
)

review_system = ReviewSystem(
    config=config,
    unipile_client=unipile_client  # Real client, not mock!
)

# Set up Slack routes
setup_slack_routes(
    fastapi_app=app,
    review_system=review_system,
    unipile_client=unipile_client
)

# Start server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

### Step 4: Test End-to-End

1. **Send a draft review notification**:

```python
# In your automation code
draft = draft_generator.generate_drafts(...)
review = review_system.submit_for_review(
    draft=draft[0],
    thread_id="thread_001",
    lead_name="Test Lead",
    conversation_context="Test conversation"
)
# → Notification sent to Slack
```

2. **Check Slack**:
   - You should see draft review message
   - With Approve/Reject/Edit buttons

3. **Click "Approve" Button**:
   - Slack sends POST to your API
   - API calls `approve_draft()`
   - Message sent to LinkedIn
   - Slack message updates to show "✅ Draft Approved and Sent!"

4. **Check LinkedIn**:
   - Message should appear in the LinkedIn chat!

## Environment Variables Required

```bash
# .env or Doppler

# Unipile (for LinkedIn messaging)
UNIPILE_API_KEY=your_key_here
UNIPILE_DSN=api1.unipile.com:13111

# Slack (for notifications)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/T.../B.../xxx
SLACK_CHANNEL_ID=C123456789  # Optional - webhook default used if not set
```

## API Endpoints

### POST /slack/interactions

Receives Slack button click callbacks.

**Request** (sent by Slack):
```
POST /slack/interactions
Content-Type: application/x-www-form-urlencoded

payload={
  "type": "block_actions",
  "user": {"id": "U123", "name": "John Doe"},
  "actions": [{"action_id": "approve_draft_abc123"}],
  "response_url": "https://hooks.slack.com/actions/..."
}
```

**Response**:
```json
{
  "text": "✅ Draft Approved and Sent to LinkedIn!",
  "blocks": [...],
  "replace_original": true
}
```

### GET /health

Health check endpoint.

**Response**:
```json
{
  "status": "ok",
  "service": "slack-handler",
  "review_system_configured": true,
  "unipile_configured": true
}
```

## Troubleshooting

### Issue: "Slack says 'We had trouble connecting to your endpoint'"

**Solution**:
1. Make sure API is running: `curl http://localhost:8000/health`
2. Make sure ngrok is running and URL is correct
3. Check Request URL in Slack app settings matches your ngrok URL
4. Look for errors in API logs

### Issue: "Button click does nothing"

**Solution**:
1. Check API logs for errors
2. Verify `/slack/interactions` endpoint exists: `curl http://localhost:8000/health`
3. Check Slack Request URL is configured
4. Check ReviewSystem has UnipileClient configured

### Issue: "Message not sent to LinkedIn"

**Solution**:
1. Check UnipileClient is configured (not None)
2. Check UNIPILE_API_KEY is set
3. Look for errors in `_send_approved_draft()` logs
4. Test UnipileClient separately

### Issue: "Draft not found"

**Solution**:
1. Make sure draft was submitted via `submit_for_review()` first
2. Check draft_id in action_id matches actual draft
3. Verify `_drafts` dict contains the draft

## Security Considerations

### Slack Request Verification

For production, you should verify Slack requests are authentic:

```python
import hmac
import hashlib

def verify_slack_request(request: Request, signing_secret: str):
    """Verify request is from Slack."""
    timestamp = request.headers.get("X-Slack-Request-Timestamp")
    signature = request.headers.get("X-Slack-Signature")
    body = await request.body()

    # Verify timestamp (prevent replay attacks)
    if abs(time.time() - int(timestamp)) > 60 * 5:
        return False

    # Verify signature
    sig_basestring = f"v0:{timestamp}:{body.decode()}"
    expected_signature = "v0=" + hmac.new(
        signing_secret.encode(),
        sig_basestring.encode(),
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(expected_signature, signature)
```

Add this check to `/slack/interactions` handler in production.

## Next Steps

1. **Deploy API** (choose ngrok for testing or Railway for production)
2. **Configure Slack app** Request URL
3. **Test with real Slack** button clicks
4. **Monitor logs** to ensure messages are sent
5. **Add security** (request verification) for production

## Questions?

- Check logs in `/var/log/` or CloudWatch
- Test with mock first: `python3 test_slack_button_integration.py`
- Verify each component separately before testing end-to-end

---

**Status**: ✅ Complete and tested (mock mode)

**Ready for**: Production deployment with real Slack + LinkedIn

**Last Updated**: 2026-01-19
