# LinkedIn Automation - Module Testing Guide

**Purpose**: Test each module independently to verify it works

**Philosophy**: Test piece by piece, not end-to-end (that requires Unipile + n8n + real LinkedIn)

---

## Quick Test All Modules

```bash
# Run all tests in sequence
bash docs/linkedin/test_all_modules.sh
```

---

## Module-by-Module Tests

### Module 1: Intent Classifier

**File**: `src/linkedin/intent_classifier.py`

**What it does**: Classifies what a LinkedIn message sender wants

**Test Command**:
```bash
python3 << 'EOF'
from src.linkedin.intent_classifier import IntentClassifier

# Initialize (uses OpenRouter API key from env)
classifier = IntentClassifier()

# Test cases
test_messages = [
    ("Hi, I'd love to schedule a call to discuss your services", "interested_open"),
    ("This looks interesting but I'm busy until next month", "interested_busy"),
    ("What's your pricing for the B2B package?", "clarification"),
    ("Not interested, thanks", "not_interested"),
]

print("=== Intent Classifier Tests ===\n")
for message, expected in test_messages:
    result = classifier.classify(message, conversation_context="")
    status = "✓" if result.intent.value == expected else "✗"
    print(f"{status} Message: \"{message[:50]}...\"")
    print(f"  Expected: {expected}")
    print(f"  Got: {result.intent.value} (confidence: {result.confidence:.2f})")
    print(f"  Reasoning: {result.reasoning}\n")
EOF
```

**Expected Output**:
```
✓ All intents classified correctly
✓ Confidence scores > 0.6
✓ Reasoning provided for each classification
```

**If fails**: Check `OPENROUTER_API_KEY` is set in Doppler

---

### Module 2: Draft Generator

**File**: `src/linkedin/draft_generator.py`

**What it does**: Generates 3-5 reply variants with risk scores

**Test Command**:
```bash
python3 << 'EOF'
from src.linkedin.draft_generator import DraftGenerator
from src.linkedin.schemas import MessageIntent

generator = DraftGenerator()

# Test case
thread_id = "test_thread_123"
message_id = "test_msg_456"
message_content = "Hi, I'm interested in your B2B web development services"
intent = MessageIntent.INTERESTED_OPEN

print("=== Draft Generator Test ===\n")
print(f"Message: {message_content}")
print(f"Intent: {intent.value}\n")

drafts = generator.generate_drafts(
    thread_id=thread_id,
    message_id=message_id,
    message_content=message_content,
    intent=intent,
    conversation_context="",
    client_tone="professional",
    allowed_ctas=["Schedule a call", "Book a demo", "Learn more"],
    forbidden_statements=["guaranteed results", "100% success"],
    num_variants=3
)

print(f"Generated {len(drafts)} drafts:\n")
for i, draft in enumerate(drafts, 1):
    print(f"Draft {i}:")
    print(f"  Risk Level: {draft.risk_level.value}")
    print(f"  Delay: {draft.delay_seconds / 60:.1f} minutes")
    print(f"  Content: {draft.content[:100]}...")
    print()
EOF
```

**Expected Output**:
```
✓ Generated 3-5 drafts
✓ Each draft has risk level (LOW/MEDIUM/HIGH)
✓ Each draft has delay calculated (2-30 minutes)
✓ No forbidden statements in any draft
```

---

### Module 3: Lead Classifier

**File**: `src/linkedin/lead_classifier.py`

**What it does**: Classifies leads as Hot/Warm/Cold

**Test Command**:
```bash
python3 << 'EOF'
from src.linkedin.lead_classifier import LeadClassifier

classifier = LeadClassifier()

# Test cases
test_cases = [
    {
        "conversation": "User: We need to scale our B2B sales pipeline. What's your pricing and timeline?\nMe: Thanks for reaching out!",
        "expected_status": "hot",
        "name": "John Doe",
        "company": "Acme Corp",
        "job_title": "VP of Sales"
    },
    {
        "conversation": "User: This looks interesting. Can you send me some case studies to review?\nMe: Sure, I'll send over some examples.",
        "expected_status": "warm",
        "name": "Jane Smith",
        "company": "TechStart Inc",
        "job_title": "Marketing Director"
    },
    {
        "conversation": "User: Just browsing LinkedIn, came across your profile\nMe: Thanks for connecting!",
        "expected_status": "cold",
        "name": "Bob Wilson",
        "company": "Unknown",
        "job_title": "Software Engineer"
    }
]

print("=== Lead Classifier Tests ===\n")
for test in test_cases:
    result = classifier.classify(
        conversation=test["conversation"],
        lead_name=test.get("name"),
        company=test.get("company"),
        job_title=test.get("job_title")
    )
    status = "✓" if result.status.value == test["expected_status"] else "✗"

    print(f"{status} Conversation: \"{test['conversation'][:60]}...\"")
    print(f"  Expected: {test['expected_status']}")
    print(f"  Got: {result.status.value} (confidence: {result.confidence:.2f})")
    print(f"  Interest Level: {result.interest_level}")
    print(f"  Pain Points: {result.pain_points}")
    print(f"  Next Action: {result.next_action}\n")
EOF
```

**Expected Output**:
```
✓ hot leads identified correctly (mentions pricing, timeline, urgency)
✓ warm leads identified (interested but not ready)
✓ cold leads identified (casual browsing)
✓ Pain points extracted
✓ Next actions suggested
```

---

### Module 4: Safety - Kill Switch

**File**: `src/linkedin/safety/kill_switch.py`

**What it does**: Emergency stop for automation (global or per-account)

**Test Command**:
```bash
python3 << 'EOF'
from src.linkedin.safety.kill_switch import KillSwitch
from src.linkedin.db.init_db import init_database

# Initialize database and kill switch
session = init_database()
kill_switch = KillSwitch(session)

account_id = "test_account_1"

print("=== Kill Switch Tests ===\n")

# Test 1: Initial state (not active)
print("Test 1: Initial state")
is_active = kill_switch.is_active(account_id)
print(f"  Kill switch active: {is_active}")
print(f"  Expected: False")
print(f"  Status: {'✓' if not is_active else '✗'}\n")

# Test 2: Activate kill switch
print("Test 2: Activate kill switch")
kill_switch.activate(account_id, reason="Testing", activated_by="test_script")
is_active = kill_switch.is_active(account_id)
print(f"  Kill switch active: {is_active}")
print(f"  Expected: True")
print(f"  Status: {'✓' if is_active else '✗'}\n")

# Test 3: Deactivate kill switch
print("Test 3: Deactivate kill switch")
kill_switch.deactivate(account_id)
is_active = kill_switch.is_active(account_id)
print(f"  Kill switch active: {is_active}")
print(f"  Expected: False")
print(f"  Status: {'✓' if not is_active else '✗'}\n")

# Test 4: Global kill switch
print("Test 4: Global kill switch")
kill_switch.activate_global(reason="System maintenance", activated_by="test_script")
is_active_global = kill_switch.is_global_active()
is_active_account = kill_switch.is_active(account_id)
print(f"  Global kill switch active: {is_active_global}")
print(f"  Account blocked by global: {is_active_account}")
print(f"  Status: {'✓' if is_active_global and is_active_account else '✗'}\n")

# Cleanup
kill_switch.deactivate_global()
session.close()
EOF
```

**Expected Output**:
```
✓ Kill switch initially inactive
✓ Activates successfully
✓ Deactivates successfully
✓ Global kill switch blocks all accounts
```

---

### Module 5: Safety - Rate Limiter

**File**: `src/linkedin/safety/rate_limiter.py`

**What it does**: Enforces daily/hourly message limits

**Test Command**:
```bash
python3 << 'EOF'
from src.linkedin.safety.rate_limiter import RateLimiter
from src.linkedin.db.init_db import init_database

session = init_database()
rate_limiter = RateLimiter(session)

account_id = "test_account_1"
daily_limit = 20
hourly_limit = 5

print("=== Rate Limiter Tests ===\n")

# Test 1: Check limits (should be clear initially)
print("Test 1: Initial state")
is_exceeded = rate_limiter.is_exceeded(account_id, daily_limit, hourly_limit)
print(f"  Rate limit exceeded: {is_exceeded}")
print(f"  Expected: False")
print(f"  Status: {'✓' if not is_exceeded else '✗'}\n")

# Test 2: Record messages until hourly limit hit
print("Test 2: Hit hourly limit")
for i in range(hourly_limit):
    rate_limiter.record_message(account_id, message_id=f"msg_{i}")
    print(f"  Recorded message {i+1}/{hourly_limit}")

is_exceeded = rate_limiter.is_exceeded(account_id, daily_limit, hourly_limit)
print(f"  Rate limit exceeded: {is_exceeded}")
print(f"  Expected: True (hit hourly limit)")
print(f"  Status: {'✓' if is_exceeded else '✗'}\n")

# Test 3: Get current usage
print("Test 3: Check usage stats")
usage = rate_limiter.get_usage(account_id)
print(f"  Hourly count: {usage['hourly_count']}/{hourly_limit}")
print(f"  Daily count: {usage['daily_count']}/{daily_limit}")
print(f"  Status: {'✓' if usage['hourly_count'] == hourly_limit else '✗'}\n")

session.close()
EOF
```

**Expected Output**:
```
✓ Initially no limits exceeded
✓ Hourly limit enforced after 5 messages
✓ Usage tracking accurate
```

---

### Module 6: Safety - Message Guard

**File**: `src/linkedin/safety/message_guard.py`

**What it does**: Prevents too many consecutive messages to same thread

**Test Command**:
```bash
python3 << 'EOF'
from src.linkedin.safety.message_guard import MessageGuard
from src.linkedin.db.init_db import init_database

session = init_database()
message_guard = MessageGuard(session)

thread_id = "thread_test_1"
max_consecutive = 2

print("=== Message Guard Tests ===\n")

# Test 1: First message (should be allowed)
print("Test 1: First message")
is_blocked = message_guard.is_blocked(thread_id, max_consecutive)
print(f"  Blocked: {is_blocked}")
print(f"  Expected: False")
print(f"  Status: {'✓' if not is_blocked else '✗'}\n")

# Test 2: Record consecutive messages
print("Test 2: Record consecutive messages")
for i in range(max_consecutive):
    message_guard.record_outbound(thread_id, message_id=f"msg_{i}")
    print(f"  Recorded message {i+1}/{max_consecutive}")

# Test 3: Check if blocked after max consecutive
print("\nTest 3: Check if blocked after max consecutive")
is_blocked = message_guard.is_blocked(thread_id, max_consecutive)
print(f"  Blocked: {is_blocked}")
print(f"  Expected: True (hit consecutive limit)")
print(f"  Status: {'✓' if is_blocked else '✗'}\n")

# Test 4: Record inbound (resets counter)
print("Test 4: Reset counter with inbound message")
message_guard.record_inbound(thread_id, message_id="msg_inbound")
is_blocked = message_guard.is_blocked(thread_id, max_consecutive)
print(f"  Blocked: {is_blocked}")
print(f"  Expected: False (counter reset)")
print(f"  Status: {'✓' if not is_blocked else '✗'}\n")

session.close()
EOF
```

**Expected Output**:
```
✓ First message allowed
✓ Blocks after max consecutive messages
✓ Resets counter when recipient replies
```

---

### Module 7: Safety - Delay Manager

**File**: `src/linkedin/safety/delay_manager.py`

**What it does**: Calculates random delays (2-30 min) to simulate human behavior

**Test Command**:
```bash
python3 << 'EOF'
from src.linkedin.safety.delay_manager import DelayManager

delay_manager = DelayManager()

print("=== Delay Manager Tests ===\n")

# Test 1: Short message delay
print("Test 1: Short message delay")
short_message = "Yes, let's chat"
delay = delay_manager.calculate_delay(len(short_message))
print(f"  Message length: {len(short_message)} chars")
print(f"  Delay: {delay} minutes")
print(f"  Expected: 2-10 minutes")
print(f"  Status: {'✓' if 2 <= delay <= 10 else '✗'}\n")

# Test 2: Medium message delay
print("Test 2: Medium message delay")
medium_message = "Thanks for reaching out! I'd be happy to discuss how we can help with your B2B sales pipeline. When works best for you this week?"
delay = delay_manager.calculate_delay(len(medium_message))
print(f"  Message length: {len(medium_message)} chars")
print(f"  Delay: {delay} minutes")
print(f"  Expected: 5-20 minutes")
print(f"  Status: {'✓' if 5 <= delay <= 20 else '✗'}\n")

# Test 3: Long message delay
print("Test 3: Long message delay")
long_message = "Thank you for your interest in our services. We specialize in B2B web development, focusing on scalable solutions for growing companies. I'd love to learn more about your specific needs and see if we're a good fit. Could you share a bit about your current challenges and what you're looking to achieve? Based on that, I can provide some relevant case studies and discuss next steps. Looking forward to connecting!"
delay = delay_manager.calculate_delay(len(long_message))
print(f"  Message length: {len(long_message)} chars")
print(f"  Delay: {delay} minutes")
print(f"  Expected: 10-30 minutes")
print(f"  Status: {'✓' if 10 <= delay <= 30 else '✗'}\n")

# Test 4: Delay with jitter (multiple calculations should vary)
print("Test 4: Jitter test (randomness)")
delays = [delay_manager.calculate_delay(100) for _ in range(5)]
print(f"  5 delays for same message length: {delays}")
print(f"  All different: {len(set(delays)) == len(delays)}")
print(f"  Status: {'✓' if len(set(delays)) > 1 else '✗'}\n")
EOF
```

**Expected Output**:
```
✓ Short messages: 2-10 min delay
✓ Medium messages: 5-20 min delay
✓ Long messages: 10-30 min delay
✓ Jitter applied (delays vary for same length)
```

---

### Module 8: Database Initialization

**File**: `src/linkedin/db/init_db.py`

**What it does**: Creates SQLite database with schema

**Test Command**:
```bash
python3 << 'EOF'
from src/linkedin.db.init_db import init_database, get_database_url
from pathlib import Path

print("=== Database Initialization Test ===\n")

# Test 1: Get database URL
print("Test 1: Get database URL")
db_url = get_database_url()
print(f"  URL: {db_url}")
print(f"  Expected: sqlite:///[project_root]/linkedin_automation.db")
print(f"  Status: {'✓' if 'linkedin_automation.db' in db_url else '✗'}\n")

# Test 2: Initialize database
print("Test 2: Initialize database")
try:
    session = init_database()
    print(f"  Session created: {session is not None}")
    print(f"  Status: ✓\n")

    # Test 3: Check tables created
    print("Test 3: Check tables exist")
    from src.linkedin.models import Base
    tables = list(Base.metadata.tables.keys())
    print(f"  Tables created: {', '.join(tables)}")
    expected_tables = ['threads', 'messages', 'drafts', 'leads', 'audit_logs']
    all_exist = all(table in tables for table in expected_tables)
    print(f"  All expected tables exist: {all_exist}")
    print(f"  Status: {'✓' if all_exist else '✗'}\n")

    session.close()
except Exception as e:
    print(f"  Error: {e}")
    print(f"  Status: ✗\n")

# Test 4: Check database file exists
print("Test 4: Database file exists")
project_root = Path(__file__).parent.parent.parent
db_path = project_root / "linkedin_automation.db"
exists = db_path.exists()
print(f"  File: {db_path}")
print(f"  Exists: {exists}")
print(f"  Status: {'✓' if exists else '✗'}\n")
EOF
```

**Expected Output**:
```
✓ Database URL correct
✓ Session created
✓ All tables created (threads, messages, drafts, leads, audit_logs)
✓ Database file exists on disk
```

---

### Module 9: API Endpoints (Health Check Only)

**File**: `src/linkedin/api.py`

**What it does**: FastAPI REST API with 6 endpoints

**Test Command** (health check only, doesn't require full server):
```bash
python3 << 'EOF'
from src.linkedin.api import app
from fastapi.testclient import TestClient

client = TestClient(app)

print("=== API Health Check Test ===\n")

# Test 1: Health check endpoint
print("Test 1: GET /health")
response = client.get("/health")
print(f"  Status Code: {response.status_code}")
print(f"  Expected: 200")
print(f"  Response: {response.json()}")
print(f"  Status: {'✓' if response.status_code == 200 else '✗'}\n")

# Test 2: OpenAPI docs available
print("Test 2: GET /docs (OpenAPI)")
response = client.get("/docs")
print(f"  Status Code: {response.status_code}")
print(f"  Expected: 200 (docs available)")
print(f"  Status: {'✓' if response.status_code == 200 else '✗'}\n")
EOF
```

**Expected Output**:
```
✓ Health check returns 200
✓ OpenAPI docs available at /docs
```

**To test full API** (requires running server):
```bash
# Terminal 1: Start server
doppler run --project ss-automation --config dev -- \
  uvicorn src.linkedin.api:app --reload

# Terminal 2: Test endpoints
curl http://localhost:8000/health
curl http://localhost:8000/docs
```

---

## Test Results Summary

After running all tests, document results here:

| Module | Status | Notes |
|--------|--------|-------|
| Intent Classifier | ⚪ Not tested | |
| Draft Generator | ⚪ Not tested | |
| Lead Classifier | ⚪ Not tested | |
| Kill Switch | ⚪ Not tested | |
| Rate Limiter | ⚪ Not tested | |
| Message Guard | ⚪ Not tested | |
| Delay Manager | ⚪ Not tested | |
| Database Init | ⚪ Not tested | |
| API Health Check | ⚪ Not tested | |

Legend:
- ✅ Pass
- ⚠️ Partial (some issues)
- ❌ Fail
- ⚪ Not tested

---

**Next**: Run these tests and update the table above with results!
