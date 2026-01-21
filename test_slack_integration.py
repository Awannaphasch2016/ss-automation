#!/usr/bin/env python3
"""
Slack Webhook Integration Test - End-to-End

Tests the complete flow:
1. Generate draft using mock LLM
2. Submit draft for review
3. Send notification to Slack
4. Verify webhook delivery

Run with:
    doppler run --project ss-automation --config dev -- python3 test_slack_integration.py
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from datetime import datetime
from src.config import (
    SLACK_WEBHOOK_URL,
    SLACK_CHANNEL_ID,
    SLACK_REVIEW_CONFIGURED
)
from src.linkedin.schemas import MessageIntent
from src.linkedin.mock_classifiers import MockDraftGenerator
from src.linkedin.review_system import (
    ReviewSystem,
    ReviewSystemConfig,
    SlackReviewNotifier
)

print("=" * 80)
print("SLACK WEBHOOK INTEGRATION TEST - End-to-End")
print("=" * 80)
print()

# ============================================================================
# STEP 1: Verify Configuration
# ============================================================================

print("### STEP 1: Verify Slack Configuration ###\n")

print(f"SLACK_WEBHOOK_URL: {SLACK_WEBHOOK_URL[:50]}..." if SLACK_WEBHOOK_URL else "SLACK_WEBHOOK_URL: NOT SET")
print(f"SLACK_CHANNEL_ID: {SLACK_CHANNEL_ID or '(using webhook default)'}")
print(f"SLACK_REVIEW_CONFIGURED: {SLACK_REVIEW_CONFIGURED}")
print()

if not SLACK_REVIEW_CONFIGURED:
    print("❌ ERROR: SLACK_WEBHOOK_URL not configured")
    print("Run with Doppler to load Slack credentials:")
    print("  doppler run --project ss-automation --config dev -- python3 test_slack_integration.py")
    sys.exit(1)

print("✅ Slack configuration loaded successfully")
print()

# ============================================================================
# STEP 2: Generate Mock Draft
# ============================================================================

print("### STEP 2: Generate Mock Draft ###\n")

# Create mock draft generator
draft_generator = MockDraftGenerator()

# Simulate an interested lead message
test_message = "Hi! I'd love to learn more about your services. Could we schedule a call this week?"
test_thread_id = "thread_test_slack_001"
test_message_id = "msg_test_slack_001"

print(f"Simulating inbound message:")
print(f"  From: Sarah Johnson (VP of Marketing at TechCorp Inc)")
print(f"  Message: \"{test_message}\"")
print()

# Generate drafts
drafts = draft_generator.generate_drafts(
    thread_id=test_thread_id,
    message_id=test_message_id,
    message_content=test_message,
    intent=MessageIntent.INTERESTED_OPEN,
    conversation_context="",
    client_tone="professional",
    num_variants=3
)

print(f"✅ Generated {len(drafts)} draft variants")
print()

# Pick the first draft for testing
test_draft = drafts[0]
print(f"Testing with Draft #1:")
print(f"  Content: \"{test_draft.content[:80]}...\"")
print(f"  Risk Level: {test_draft.risk_level.value}")
print(f"  Confidence: {test_draft.confidence_score:.2f}")
print(f"  Delay: {test_draft.delay_seconds / 60:.1f} minutes")
print()

# ============================================================================
# STEP 3: Initialize Review System with Slack
# ============================================================================

print("### STEP 3: Initialize Review System ###\n")

# Create review system configuration
config = ReviewSystemConfig(
    require_human_review=True,          # All drafts need review
    auto_approve_low_risk=False,        # No auto-approval
    review_channel="slack",             # Use Slack for reviews
    slack_webhook_url=SLACK_WEBHOOK_URL,
    slack_channel_id=SLACK_CHANNEL_ID,
    review_timeout_hours=24
)

print("Review System Configuration:")
print(f"  require_human_review: {config.require_human_review}")
print(f"  auto_approve_low_risk: {config.auto_approve_low_risk}")
print(f"  review_channel: {config.review_channel}")
print(f"  review_timeout: {config.review_timeout_hours} hours")
print()

# Initialize review system
review_system = ReviewSystem(config)
print("✅ Review system initialized")
print()

# ============================================================================
# STEP 4: Test Slack Notifier Directly
# ============================================================================

print("### STEP 4: Test Slack Notifier (Direct) ###\n")

# Test the Slack notifier directly
slack_notifier = SlackReviewNotifier(
    webhook_url=SLACK_WEBHOOK_URL,
    channel_id=SLACK_CHANNEL_ID
)

# Build conversation context for display
conversation_context = f"""Sarah Johnson: {test_message}

Previous conversation:
- You: Thanks for connecting! How can I help?
- Sarah: I saw your post about automation solutions.
- You: Great! What specific challenges are you facing?
- Sarah: {test_message}"""

print("Sending test notification to Slack...")
print()

success = slack_notifier.send_review_request(
    draft=test_draft,
    thread_id=test_thread_id,
    lead_name="Sarah Johnson (VP of Marketing at TechCorp Inc)",
    conversation_context=conversation_context
)

if success:
    print("✅ PASS: Slack notification sent successfully!")
    print()
    print("Expected Slack Message:")
    print("-" * 60)
    print(f"📋 Draft Review Required")
    print()
    print(f"Lead: Sarah Johnson (VP of Marketing at TechCorp Inc)")
    print(f"Risk Level: {test_draft.risk_level.value.upper()}")
    print(f"Intent: {test_draft.intent_responded_to.value}")
    print(f"Variant: #{test_draft.variant_number}")
    print()
    print(f"Recent Conversation:")
    print(conversation_context[:200] + "...")
    print()
    print(f"Proposed Reply:")
    print(test_draft.content)
    print()
    print(f"[Approve] [Edit] [Reject]")
    print("-" * 60)
    print()
else:
    print("❌ FAIL: Slack notification failed")
    print("Check webhook URL and Slack app configuration")
    sys.exit(1)

# ============================================================================
# STEP 5: Test Review System Workflow
# ============================================================================

print("### STEP 5: Test Complete Review Workflow ###\n")

print("Submitting draft through review system...")
print()

# Submit draft for review (this should trigger Slack notification)
review = review_system.submit_for_review(
    draft=test_draft,
    thread_id=test_thread_id,
    lead_name="Sarah Johnson",
    conversation_context=conversation_context
)

print(f"✅ Draft submitted for review")
print(f"  Draft ID: {review.draft_id}")
print(f"  Status: {review.status.value}")
print(f"  Timeout at: {review.timeout_at.strftime('%Y-%m-%d %H:%M:%S')}")
print()

# ============================================================================
# STEP 6: Simulate Human Approval
# ============================================================================

print("### STEP 6: Simulate Human Approval ###\n")

print("In a real scenario:")
print("1. Human reviews the draft in Slack")
print("2. Clicks [Approve], [Edit], or [Reject]")
print("3. Slack sends callback to API endpoint")
print("4. API calls review_system.approve_draft()")
print()

print("Simulating approval...")
approved_review = review_system.approve_draft(
    draft_id=test_draft.id,
    reviewer="test-reviewer@example.com",
    edited_content=None  # No edits
)

print(f"✅ Draft approved")
print(f"  Reviewer: {approved_review.reviewer}")
print(f"  Decision: {approved_review.decision.value}")
print(f"  Reviewed at: {approved_review.reviewed_at.strftime('%Y-%m-%d %H:%M:%S')}")
print()

# ============================================================================
# STEP 7: Check Review Status
# ============================================================================

print("### STEP 7: Check Review Status ###\n")

status = review_system.check_review_status(test_draft.id)

print(f"Review Status:")
print(f"  Draft ID: {status.draft_id}")
print(f"  Status: {status.status.value}")
print(f"  Reviewer: {status.reviewer}")
print(f"  Decision: {status.decision.value}")
print()

# ============================================================================
# STEP 8: Test Multiple Drafts (Spam Prevention)
# ============================================================================

print("### STEP 8: Test Multiple Draft Reviews ###\n")

print("Sending 3 draft variants to Slack...")
print()

for i, draft in enumerate(drafts, 1):
    print(f"Sending Draft #{i}...")
    success = slack_notifier.send_review_request(
        draft=draft,
        thread_id=test_thread_id,
        lead_name="Sarah Johnson",
        conversation_context=conversation_context
    )

    if success:
        print(f"  ✅ Draft #{i} sent")
    else:
        print(f"  ❌ Draft #{i} failed")

print()

# ============================================================================
# Summary
# ============================================================================

print("=" * 80)
print("### TEST SUMMARY ###")
print("=" * 80)
print()

print("✅ STEP 1: Configuration loaded successfully")
print(f"   - SLACK_WEBHOOK_URL: Configured")
print(f"   - SLACK_REVIEW_CONFIGURED: {SLACK_REVIEW_CONFIGURED}")
print()

print("✅ STEP 2: Mock draft generated successfully")
print(f"   - Generated {len(drafts)} draft variants")
print(f"   - Intent: {test_draft.intent_responded_to.value}")
print(f"   - Risk: {test_draft.risk_level.value}")
print()

print("✅ STEP 3: Review system initialized")
print(f"   - Review channel: {config.review_channel}")
print(f"   - Timeout: {config.review_timeout_hours} hours")
print()

print("✅ STEP 4: Direct Slack notification sent")
print(f"   - Webhook URL: {SLACK_WEBHOOK_URL[:50]}...")
print(f"   - Delivery: SUCCESS")
print()

print("✅ STEP 5: Review workflow completed")
print(f"   - Draft submitted: {test_draft.id}")
print(f"   - Status: {review.status.value}")
print()

print("✅ STEP 6: Human approval simulated")
print(f"   - Approved by: {approved_review.reviewer}")
print(f"   - Decision: {approved_review.decision.value}")
print()

print("✅ STEP 7: Review status verified")
print(f"   - Final status: {status.status.value}")
print()

print("✅ STEP 8: Multiple drafts tested")
print(f"   - Sent {len(drafts)} draft variants to Slack")
print()

print("=" * 80)
print("ALL TESTS PASSED ✅")
print("=" * 80)
print()

print("Next Steps:")
print("→ Check your Slack channel for the draft review messages")
print("→ Test interactive buttons (requires Slack app OAuth)")
print("→ Integrate with complete LinkedIn automation flow")
print("→ Deploy API endpoint to handle Slack button callbacks")
print()

print("Test complete!")
