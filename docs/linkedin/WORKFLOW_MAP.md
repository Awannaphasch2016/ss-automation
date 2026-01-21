# LinkedIn Automation - Complete Workflow Map

**Visual Guide**: What happens from LinkedIn message → CRM record

**Status**: System is 75% complete (18/24 tasks)

---

## High-Level Flow

```
LinkedIn Inbox
      │
      │ (1) New message arrives
      ▼
┌─────────────────┐
│  Unipile API    │ ← Unified messaging platform
│  (Message Rx)   │    (connects to LinkedIn)
└────────┬────────┘
         │
         │ (2) Webhook notification
         ▼
┌─────────────────┐
│      n8n        │ ← Workflow orchestration
│  (Trigger)      │    (catches webhook)
└────────┬────────┘
         │
         │ (3) POST /linkedin/message
         ▼
╔═══════════════════════════════════════════════════════╗
║           FastAPI Backend (Python)                     ║
║                                                        ║
║  [Module 1] Message Receiver                          ║
║       ↓                                                ║
║  [Module 2] Safety Stack Check                        ║
║       ↓                                                ║
║  [Module 3] Intent Classifier (AI)                    ║
║       ↓                                                ║
║  [Module 4] Draft Generator (AI)                      ║
║       ↓                                                ║
║  [Module 5] Human Review (Slack)                      ║
║       ↓                                                ║
║  [Module 6] Lead Classifier                           ║
║       ↓                                                ║
║  [Module 7] CRM Sync (HubSpot/Sheets)                 ║
║       ↓                                                ║
║  [Module 8] Database Storage                          ║
╚═══════════════════════════════════════════════════════╝
         │
         │ (4) Response stored
         ▼
┌─────────────────┐
│  Database       │ ← SQLite (MVP)
│  (State)        │    PostgreSQL (future)
└─────────────────┘
```

---

## Detailed Module Breakdown

### Module 1: Message Receiver (API Endpoint)
**File**: `src/linkedin/api.py`
**Purpose**: Receives incoming LinkedIn messages from n8n webhook

**Input**:
```json
{
  "message_id": "msg_123",
  "thread_id": "thread_456",
  "sender": {
    "linkedin_url": "https://linkedin.com/in/johndoe",
    "name": "John Doe"
  },
  "content": "Hi, interested in your services",
  "timestamp": "2026-01-19T10:30:00Z",
  "account_id": "client_account_1"
}
```

**Process**:
1. Validate request payload (Pydantic)
2. Extract message data
3. Look up or create thread in database
4. Pass to safety stack

**Output**: Thread object with message added

**Status**: ✅ Complete (322 lines)

---

### Module 2: Safety Stack
**Files**:
- `src/linkedin/safety/kill_switch.py` (210 lines)
- `src/linkedin/safety/rate_limiter.py` (190 lines)
- `src/linkedin/safety/delay_manager.py` (180 lines)
- `src/linkedin/safety/message_guard.py` (106 lines)

**Purpose**: Prevent LinkedIn account restrictions

**Checks** (runs BEFORE any AI processing):
1. **Kill Switch**: Is automation globally disabled? Per-account disabled?
2. **Rate Limits**: Daily limit (20 msgs), Hourly limit (5 msgs)
3. **Message Guard**: Max consecutive messages to same thread (2-3)
4. **Response Delay**: Random delay 2-30 minutes (simulates human behavior)

**Process**:
```python
if kill_switch.is_active(account_id):
    return ERROR("Automation disabled")

if rate_limiter.is_exceeded(account_id):
    return ERROR("Rate limit exceeded")

if message_guard.is_blocked(thread_id):
    return ERROR("Too many consecutive messages")

delay = delay_manager.calculate_delay(message_length)
# Continue to next module...
```

**Output**:
- `PASS` → Continue to intent classifier
- `FAIL` → Return error, do not process

**Status**: ✅ Complete (all 4 safety features implemented)

---

### Module 3: Intent Classifier (AI)
**File**: `src/linkedin/intent_classifier.py` (185 lines)
**Purpose**: Understand what the sender wants

**Input**: Message text + thread history

**Process**:
1. Build prompt with message context
2. Call Claude API (via OpenRouter)
3. Parse JSON response
4. Validate confidence threshold (0.6 minimum)

**Possible Intents**:
- `interested_open`: Ready to engage (e.g., "Let's schedule a call")
- `interested_busy`: Interested but not now (e.g., "Reach out next month")
- `clarification`: Asking questions (e.g., "What's your pricing?")
- `not_interested`: Not interested (e.g., "Not a fit for us")
- `unknown`: **ESCALATE TO HUMAN** (cannot classify confidently)

**Output**:
```python
{
  "intent": "interested_open",
  "confidence": 0.85,
  "reasoning": "Sender expressed clear interest and proposed next steps"
}
```

**Status**: ✅ Complete

---

### Module 4: Draft Generator (AI)
**File**: `src/linkedin/draft_generator.py` (207 lines)
**Purpose**: Create 3-5 reply options for human to choose

**Input**: Intent + message text + thread history + client config

**Process**:
1. Load client-specific tone, CTAs, forbidden statements
2. Build prompt for Claude API
3. Generate 3-5 semantic variants (different wording, same meaning)
4. Calculate risk score for each draft (LOW/MEDIUM/HIGH)
5. Calculate delay for each draft (2-30 min + jitter)

**Output**:
```python
[
  {
    "content": "Hi John, thanks for reaching out! I'd be happy to discuss...",
    "risk_level": "LOW",
    "delay_minutes": 5,
    "variant_id": 1
  },
  {
    "content": "Hey John! Great to hear from you. Let me share...",
    "risk_level": "MEDIUM",
    "delay_minutes": 12,
    "variant_id": 2
  },
  # ... 3-5 total variants
]
```

**Status**: ✅ Complete

---

### Module 5: Human Review (Slack Integration)
**File**: `src/linkedin/slack_reviewer.py` (planned)
**Purpose**: Send drafts to Slack for human approval

**Process**:
1. Format drafts as Slack message with buttons
2. Post to configured Slack channel
3. Wait for human to approve/reject/edit
4. Return selected draft

**Slack Message Format**:
```
📨 New LinkedIn Message from John Doe
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Message: "Hi, interested in your services"
Intent: interested_open (85% confidence)

Draft Options:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[LOW RISK] Option 1:
"Hi John, thanks for reaching out! I'd be happy to discuss..."

[MEDIUM RISK] Option 2:
"Hey John! Great to hear from you. Let me share..."

[LOW RISK] Option 3:
"Hello John, I appreciate your interest. Let's connect..."

[Approve Option 1] [Approve Option 2] [Approve Option 3] [Escalate to Human]
```

**Status**: ⚠️ Partially complete (Slack integration exists, needs review UI)

---

### Module 6: Lead Classifier
**File**: `src/linkedin/lead_classifier.py` (170 lines)
**Purpose**: Qualify the lead (Hot/Warm/Cold)

**Input**: Message thread + sender profile

**Process**:
1. Analyze conversation quality
2. Extract pain points mentioned
3. Assess interest level (high/medium/low)
4. Classify lead temperature
5. Suggest next action

**Lead Categories**:
- `HOT`: Ready to buy (e.g., asked for pricing, timeline)
- `WARM`: Interested but needs nurturing (e.g., researching, comparing)
- `COLD`: Early stage (e.g., just learning about services)
- `INFO_SEEKER`: Just wants free information
- `COMPETITOR`: Might be competitor doing research

**Output**:
```python
{
  "category": "WARM",
  "interest_level": "medium",
  "pain_points": ["scaling B2B sales", "need better lead qualification"],
  "next_action": "Schedule discovery call",
  "confidence": 0.78
}
```

**Status**: ✅ Complete

---

### Module 7: CRM Sync
**Files**:
- `src/crm/hubspot_client.py` (HubSpot integration)
- `src/sheets/tracking_client.py` (Google Sheets fallback)

**Purpose**: Save lead to CRM for sales team follow-up

**Process**:
1. **Try HubSpot first** (primary):
   - Search for existing contact by LinkedIn URL
   - If not found, create new contact
   - Update with lead classification, pain points
   - Create/update deal if qualified

2. **Fallback to Google Sheets** (if HubSpot fails):
   - Append row to tracking sheet
   - Include all lead data

**Data Saved**:
```python
{
  "name": "John Doe",
  "linkedin_url": "https://linkedin.com/in/johndoe",
  "lead_category": "WARM",
  "interest_level": "medium",
  "pain_points": ["scaling B2B sales"],
  "first_message": "Hi, interested in your services",
  "conversation_link": "https://linkedin.com/messaging/thread/...",
  "classified_at": "2026-01-19T10:35:00Z"
}
```

**Status**: ✅ HubSpot complete, ✅ Sheets complete

---

### Module 8: Database Storage
**Files**:
- `src/linkedin/models.py` (243 lines, SQLAlchemy ORM)
- `src/linkedin/db/init_db.py` (database initialization)

**Purpose**: Store all automation state for audit trail

**Tables**:
1. **threads**: Conversation threads with safety counters
2. **messages**: All messages (inbound + outbound)
3. **drafts**: Generated draft options with risk scores
4. **leads**: Classified leads with deduplication
5. **audit_logs**: Complete audit trail (who did what when)

**Process**:
1. Save thread state
2. Save message
3. Save draft variants
4. Save lead classification
5. Log all actions to audit_logs

**Status**: ✅ Complete (SQLite ready, PostgreSQL migration path documented)

---

## Safety Features (Critical - ALL P0)

### 1. Response Delays (PREVENTS BOT DETECTION)
- **Min delay**: 2 minutes
- **Max delay**: 30 minutes
- **Jitter**: Random +/- 20%
- **Adapts to**: Message length (longer messages = longer delays)

### 2. Rate Limits (PREVENTS ACCOUNT RESTRICTIONS)
- **Daily limit**: 20 messages per account (configurable)
- **Hourly limit**: 5 messages per account (configurable)
- **Per-thread**: Max 2-3 consecutive messages without response

### 3. Message Guards (PREVENTS SPAM APPEARANCE)
- Blocks sending if already sent 2-3 messages to same thread
- Requires recipient reply before continuing
- Prevents "pushy" behavior

### 4. Kill Switch (EMERGENCY STOP)
- **Global**: Stop all automation across all accounts
- **Per-account**: Stop automation for specific LinkedIn account
- **Activation**: Via API or manual database update

---

## Data Flow Example

**Scenario**: John Doe sends "Hi, interested in your B2B services"

### Step-by-Step:

1. **Message Arrives** (Unipile)
   - LinkedIn detects new message
   - Unipile webhook fires
   - n8n catches webhook

2. **API Receives** (Module 1)
   ```
   POST /linkedin/message
   Status: 200 OK
   Thread: thread_456 (new)
   ```

3. **Safety Check** (Module 2)
   ```
   Kill Switch: ✅ PASS (not disabled)
   Rate Limit: ✅ PASS (5/20 daily, 1/5 hourly)
   Message Guard: ✅ PASS (first message in thread)
   Delay: 5 minutes calculated
   ```

4. **Intent Classification** (Module 3)
   ```
   Intent: interested_open
   Confidence: 0.85
   Reasoning: "Expressed clear interest in services"
   ```

5. **Draft Generation** (Module 4)
   ```
   Generated 3 drafts:
   - Option 1 (LOW risk, 5 min delay)
   - Option 2 (MEDIUM risk, 12 min delay)
   - Option 3 (LOW risk, 8 min delay)
   ```

6. **Human Review** (Module 5)
   ```
   Slack notification sent
   Human approves: Option 1
   ```

7. **Lead Classification** (Module 6)
   ```
   Category: WARM
   Interest: medium
   Pain Points: ["B2B services", "interested in solutions"]
   Next Action: "Schedule discovery call"
   ```

8. **CRM Sync** (Module 7)
   ```
   HubSpot: ✅ Contact created
   Contact ID: 12345678
   Deal: Created "John Doe - B2B Services Inquiry"
   ```

9. **Database Storage** (Module 8)
   ```
   Thread saved: thread_456
   Message saved: msg_123
   Drafts saved: 3 variants
   Lead saved: lead_789
   Audit log: All actions logged
   ```

10. **Response Sent** (after 5 min delay)
    ```
    Via Unipile: Reply sent to John Doe
    Status: 200 OK
    Message ID: msg_124
    ```

---

## What's NOT Built Yet (25% remaining)

### Phase 5: Testing & Deployment (3/6 tasks remaining)

1. ⚠️ **Integration Tests**: End-to-end test suite
2. ⚠️ **Deployment Setup**: Production infrastructure (AWS/Docker)
3. ⚠️ **Monitoring**: Alerts for failures, rate limit warnings

---

## How to Test Each Module

See `TESTING_GUIDE.md` (to be created) for commands to test each module independently.

---

**Last Updated**: 2026-01-19
**Created by**: Claude via /step command
