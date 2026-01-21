# Real Slack Button Test - Setup Guide

## Overview

You're about to test the complete Slack → LinkedIn integration with **real Slack buttons**.

When you click "Approve" in Slack, the message will be sent to your LinkedIn chat.

## Safety Mode Options

**SAFE MODE** (Recommended for first test):
- Uses MockUnipileClient
- Shows what would be sent, but doesn't actually send to LinkedIn
- You can see the full flow without risk

**LIVE MODE** (Real LinkedIn):
- Uses real UnipileClient
- Actually sends message to LinkedIn
- ⚠️ Be careful - this sends real messages!

## Step-by-Step Setup

### Step 1: Start the Server

Open **Terminal 1** and run:

```bash
# With Doppler (loads Slack webhook)
doppler run --project ss-automation --config dev -- python3 start_slack_server.py

# Or without Doppler (mock Slack notifications)
python3 start_slack_server.py
```

**What happens**:
- Server starts on http://localhost:8000
- You'll be asked if you want to use REAL or MOCK LinkedIn sending
- Choose MOCK for your first test (safe)

**Expected output**:
```
================================================================================
SERVER READY
================================================================================

Server will start on: http://0.0.0.0:8000

Next Steps:
1. In another terminal, start ngrok...
```

### Step 2: Start ngrok

Open **Terminal 2** and run:

```bash
ngrok http 8000
```

**Expected output**:
```
ngrok

Session Status                online
Account                       Your Account
Version                       3.x.x
Region                        United States (us)
Latency                       -
Web Interface                 http://127.0.0.1:4040
Forwarding                    https://abc123.ngrok.io -> http://localhost:8000

Connections                   ttl     opn     rt1     rt5     p50     p90
                              0       0       0.00    0.00    0.00    0.00
```

**Important**: Copy the HTTPS URL (e.g., `https://abc123.ngrok.io`)

### Step 3: Configure Slack App

1. **Go to Slack App Settings**:
   - Visit: https://api.slack.com/apps
   - Select your app (the one with SLACK_WEBHOOK_URL)

2. **Enable Interactivity**:
   - Click "Interactivity & Shortcuts" in left sidebar
   - Toggle "Interactivity" to **ON**

3. **Set Request URL**:
   - Paste your ngrok URL + `/slack/interactions`
   - Example: `https://abc123.ngrok.io/slack/interactions`
   - Click "Save Changes"

4. **Verify**:
   - Slack will send a test request
   - Should show ✅ "Verified"

**Screenshot of what to configure**:
```
Interactivity & Shortcuts
├─ Interactivity: [ON]
├─ Request URL: https://abc123.ngrok.io/slack/interactions
│  Status: ✅ Verified
└─ Options Load URL: (leave empty)
```

### Step 4: Send Test Notification

Open **Terminal 3** and run:

```bash
curl -X POST http://localhost:8000/test/send-notification \
  -H 'Content-Type: application/json' \
  -d '{
    "lead_name": "Sarah Johnson",
    "message_content": "Hi! I'\''d love to learn more about your services."
  }'
```

**Expected response**:
```json
{
  "status": "success",
  "message": "Test notification sent to Slack",
  "draft_id": "draft_mock_...",
  "thread_id": "thread_last_chat_mock",
  "instructions": [
    "1. Check your Slack channel for the draft review message",
    "2. Click the 'Approve' button",
    "3. Message will be sent to LinkedIn chat: thread_last_chat_mock"
  ]
}
```

### Step 5: Test in Slack

1. **Go to your Slack channel**
   - You should see a draft review message
   - With Approve/Reject/Edit buttons

2. **Click "Approve" button**
   - Slack sends callback to your ngrok URL
   - Server processes the approval
   - Message sent to LinkedIn (or mocked)

3. **Check the result**:
   - Slack message updates to "✅ Draft Approved and Sent!"
   - Check Terminal 1 for logs

**In Terminal 1, you should see**:
```
📤 MOCK: Would send to LinkedIn chat: thread_last_chat_mock
   Content: Hi! Thanks for reaching out. I'd be happy to discuss...

INFO: Received Slack interaction: block_actions
INFO: Action: approve_draft_mock_...
INFO: User: Your Name
INFO: ✅ Draft approved: draft_mock_...
INFO: Reviewer: yourname@slack
```

### Step 6: Verify Success

Check these indicators:

✅ **Slack message updated**:
- Old message replaced with "✅ Draft Approved and Sent!"
- Shows reviewer name and timestamp

✅ **Server logs show**:
- "Received Slack interaction: block_actions"
- "Draft approved: [draft_id]"
- "Message sent successfully" (or mock message)

✅ **LinkedIn chat** (if using real UnipileClient):
- Message appears in the chat
- Sent from your LinkedIn account

## Troubleshooting

### Issue: "We had trouble connecting to your endpoint"

**Check**:
1. Server is running: `curl http://localhost:8000/health`
2. ngrok is running: Check Terminal 2
3. Request URL matches ngrok URL exactly
4. URL ends with `/slack/interactions` (not just `/slack`)

**Fix**:
```bash
# Verify server is accessible
curl http://localhost:8000/health

# Should return:
# {"status":"ok","service":"slack-handler",...}
```

### Issue: "Button click does nothing"

**Check Terminal 1 logs**:
- Should see "Received Slack interaction"
- If you see errors, check the error message

**Common causes**:
- Slack Request URL not set
- Wrong ngrok URL (changed after restart)
- Server crashed (restart Terminal 1)

### Issue: "Draft not found"

**Cause**: Draft wasn't submitted properly

**Fix**: Send test notification again:
```bash
curl -X POST http://localhost:8000/test/send-notification \
  -H 'Content-Type: application/json' \
  -d '{"lead_name": "Test"}'
```

### Issue: Message sent to wrong LinkedIn chat

**Expected behavior**:
- In MOCK mode: Uses `thread_last_chat_mock` (not a real chat)
- In REAL mode: Uses actual thread_id from your LinkedIn

**To specify chat**:
```bash
curl -X POST http://localhost:8000/test/send-notification \
  -H 'Content-Type: application/json' \
  -d '{
    "lead_name": "Test",
    "thread_id": "your_actual_linkedin_thread_id"
  }'
```

## Testing Different Scenarios

### Test 1: Approve Button
```bash
# Send notification
curl -X POST http://localhost:8000/test/send-notification \
  -H 'Content-Type: application/json' \
  -d '{"lead_name": "Test Approve"}'

# Go to Slack and click "Approve"
# ✅ Should send message
```

### Test 2: Reject Button
```bash
# Send notification
curl -X POST http://localhost:8000/test/send-notification \
  -H 'Content-Type: application/json' \
  -d '{"lead_name": "Test Reject"}'

# Go to Slack and click "Reject"
# ❌ Should NOT send message
```

### Test 3: Multiple Drafts
```bash
# Send 3 notifications
for i in {1..3}; do
  curl -X POST http://localhost:8000/test/send-notification \
    -H 'Content-Type: application/json' \
    -d "{\"lead_name\": \"Test $i\"}"
done

# Go to Slack and approve each one
# ✅ All should work independently
```

## Switching to Real LinkedIn

Once you've tested with MOCK mode and everything works:

1. **Stop the server** (Ctrl+C in Terminal 1)

2. **Restart with REAL mode**:
```bash
doppler run --project ss-automation --config dev -- python3 start_slack_server.py

# When asked: "Use REAL UnipileClient?"
# Type: y
```

3. **⚠️ Warning**: This will send REAL messages to LinkedIn!

4. **Test carefully**: Use a test LinkedIn account or your own chat

5. **Specify thread_id** when sending notification:
```bash
curl -X POST http://localhost:8000/test/send-notification \
  -H 'Content-Type: application/json' \
  -d '{
    "lead_name": "Real Person",
    "thread_id": "your_real_linkedin_thread_id"
  }'
```

## Cleanup

When done testing:

1. **Stop server**: Ctrl+C in Terminal 1
2. **Stop ngrok**: Ctrl+C in Terminal 2
3. **(Optional) Disable Slack Interactivity**:
   - Go back to Slack app settings
   - Toggle Interactivity to OFF
   - This prevents accidental button clicks

## Next Steps

Once this works:

1. **Integrate with main application**:
   - Use `setup_slack_routes()` in your main API
   - Deploy to production (Railway/Heroku/Render)

2. **Add security** (production):
   - Verify Slack request signatures
   - Add rate limiting
   - Add error monitoring

3. **Enhance features**:
   - Implement "Edit" button (opens modal)
   - Add draft variant selection
   - Add approval notes/comments

## Summary

**You're testing**:
- ✅ Slack notification with buttons
- ✅ Button click → API callback
- ✅ Approval → Message sending
- ✅ Full end-to-end flow

**Safe to test** because:
- MOCK mode doesn't send real messages
- You control when to switch to REAL mode
- Clear logs show exactly what's happening

**Ready?** Start with Step 1 in Terminal 1!
