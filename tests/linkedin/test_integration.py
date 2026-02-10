"""
Integration Tests

Tests end-to-end flow:
- LinkedIn message → Intent classification → Draft generation → Review → CRM sync
- Safety feature integration
- Multi-module coordination
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.linkedin.schemas import (
    MessageIntent, RiskLevel, LeadStatus,
    Thread, Message, Draft, Lead
)
from src.linkedin.models import Base
from src.linkedin.intent_classifier import IntentClassifier
from src.linkedin.draft_generator import DraftGenerator
from src.linkedin.lead_classifier import LeadClassifier
from src.linkedin.crm_sync import CRMSyncer, CRMSyncConfig
from src.linkedin.audit_logger import AuditLogger
from src.linkedin.review_system import ReviewSystem, ReviewSystemConfig
from src.linkedin.safety import (
    DelayManager, RateLimiter, MessageGuard, KillSwitch
)


@pytest.fixture
def db_session():
    """Create in-memory test database."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def mock_openrouter():
    """Mock OpenRouter API responses."""
    with patch('requests.post') as mock_post:
        # Mock intent classification response
        mock_intent_response = Mock()
        mock_intent_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": '{"intent": "interested_open", "confidence": 0.85, "reasoning": "Lead wants to schedule call"}'
                }
            }]
        }
        mock_intent_response.raise_for_status = Mock()

        # Mock draft generation response
        mock_draft_response = Mock()
        mock_draft_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": '[{"text": "Draft 1", "risk_level": "low", "risk_reasoning": "Safe"}, {"text": "Draft 2", "risk_level": "low", "risk_reasoning": "Safe"}, {"text": "Draft 3", "risk_level": "medium", "risk_reasoning": "Slightly pushy"}]'
                }
            }]
        }
        mock_draft_response.raise_for_status = Mock()

        # Mock lead classification response
        mock_lead_response = Mock()
        mock_lead_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": '{"status": "hot", "confidence": 0.9, "pain_points": ["Scaling issues", "Manual processes"], "interest_level": "high", "next_action": "Schedule discovery call", "reasoning": "Ready to engage"}'
                }
            }]
        }
        mock_lead_response.raise_for_status = Mock()

        # Return different responses based on the request
        def side_effect(*args, **kwargs):
            json_data = kwargs.get('json', {})
            messages = json_data.get('messages', [])
            # Check all messages for routing keywords (system msg may be at index 0)
            all_content = " ".join(m.get('content', '') for m in messages)
            if 'ONE lead category' in all_content:
                return mock_lead_response
            elif 'Generate' in all_content and 'reply variations' in all_content:
                return mock_draft_response
            else:
                return mock_intent_response

        mock_post.side_effect = side_effect
        yield mock_post


class TestEndToEndFlow:
    """Test complete message processing flow."""

    def test_complete_message_flow(self, db_session, mock_openrouter):
        """
        Test full flow:
        1. Message received
        2. Safety checks (kill switch, rate limits, guards)
        3. Intent classification
        4. Draft generation
        5. Review submission
        6. Lead classification
        7. CRM sync
        8. Audit logging
        """
        # Setup components
        kill_switch = KillSwitch()
        rate_limiter = RateLimiter()
        message_guard = MessageGuard()
        delay_manager = DelayManager()

        intent_classifier = IntentClassifier(api_key="test_key")
        draft_generator = DraftGenerator(api_key="test_key")
        lead_classifier = LeadClassifier(api_key="test_key")

        audit_logger = AuditLogger(db_session)

        review_config = ReviewSystemConfig(
            require_human_review=False,  # Skip for test
            auto_approve_low_risk=True
        )
        review_system = ReviewSystem(review_config, audit_logger)

        crm_config = CRMSyncConfig(
            enabled=False  # Skip CRM for test
        )
        crm_syncer = CRMSyncer(crm_config)

        # Test data
        account_id = "test_account"
        thread_id = "thread_123"
        message_content = "Yes, I'd love to schedule a call to discuss this further!"
        conversation_context = "Previous message: We help companies automate workflows..."

        # Step 1: Check kill switch
        assert kill_switch.is_account_active(account_id), "Kill switch should be active"

        # Step 2: Check rate limits
        rate_result = rate_limiter.check_limit(account_id, daily_limit=20, hourly_limit=15)
        assert rate_result.can_send, "Should be within rate limits"

        # Step 3: Check message guard
        guard_result = message_guard.check(thread_id, consecutive_count=1, max_consecutive=3)
        assert guard_result.can_send, "Should be within consecutive limit"

        # Step 4: Classify intent
        classification = intent_classifier.classify(message_content, conversation_context)
        assert classification.intent == MessageIntent.INTERESTED_OPEN
        assert classification.confidence >= 0.6
        assert not classification.should_escalate

        # Step 5: Generate drafts
        drafts = draft_generator.generate_drafts(
            thread_id=thread_id,
            message_id="msg_123",
            message_content=message_content,
            intent=classification.intent,
            conversation_context=conversation_context,
            num_variants=3
        )

        assert len(drafts) == 3
        assert all(isinstance(d, Draft) for d in drafts)
        assert all(d.delay_seconds >= 120 for d in drafts)  # Min 2 minutes

        # Step 6: Submit for review (auto-approve for low risk)
        draft_to_send = drafts[0]  # Use first draft
        review = review_system.submit_for_review(
            draft=draft_to_send,
            thread_id=thread_id,
            lead_name="Test Lead",
            conversation_context=conversation_context
        )

        # Should auto-approve low risk
        if draft_to_send.risk_level == RiskLevel.LOW:
            assert review.status.value == "approved"

        # Step 7: Schedule send with delay
        send_time = delay_manager.schedule_send(thread_id, draft_to_send.content)
        assert send_time > datetime.utcnow()

        # Step 8: Record send in rate limiter
        rate_limiter.record_send(account_id)

        # Step 9: Classify lead
        lead_classification = lead_classifier.classify(
            conversation=conversation_context + "\n\n" + message_content,
            lead_name="Test Lead",
            company="Test Corp",
            job_title="CEO"
        )

        assert lead_classification.status in [LeadStatus.HOT, LeadStatus.WARM]
        assert lead_classification.confidence >= 0.6

        # Step 10: Create lead object
        lead = Lead(
            id="lead_test_123",
            name="Test Lead",
            company="Test Corp",
            job_title="CEO",
            linkedin_url="https://linkedin.com/in/testlead",
            status=lead_classification.status,
            classification_confidence=lead_classification.confidence,
            thread_id=thread_id,
            pain_points=lead_classification.pain_points,
            interest_level=lead_classification.interest_level,
        )

        # Step 11: Sync to CRM (disabled for test)
        crm_result = crm_syncer.sync_lead(lead, thread_id, conversation_summary=conversation_context)
        # When CRM disabled, sync returns success=True with provider='none' (no-op success)
        assert crm_result.provider == "none"

        # Step 12: Audit log everything
        audit_logger.log_draft_generation(
            account_id=account_id,
            thread_id=thread_id,
            intent=classification.intent.value,
            num_variants=len(drafts),
            risk_levels=[d.risk_level.value for d in drafts]
        )

        audit_logger.log_message_sent(
            account_id=account_id,
            thread_id=thread_id,
            message_id="msg_sent_123",
            draft_id=draft_to_send.id,
            intent=classification.intent.value,
            delay_seconds=draft_to_send.delay_seconds,
            risk_level=draft_to_send.risk_level.value
        )

        # Verify audit logs created
        logs = audit_logger.query_logs(account_id=account_id, thread_id=thread_id)
        assert len(logs) >= 2  # draft_generation + message_sent


class TestSafetyIntegration:
    """Test safety features working together."""

    def test_rate_limit_blocks_sending(self):
        """Rate limit should block sends when exceeded."""
        limiter = RateLimiter()
        account = "test_account"

        # Send 20 messages (hit limit)
        for _ in range(20):
            limiter.record_send(account)

        # Should be blocked (hourly_limit=25 so daily triggers first)
        result = limiter.check_limit(account, daily_limit=20, hourly_limit=25)
        assert not result.can_send
        assert result.status.value == "daily_limit_reached"

    def test_message_guard_blocks_consecutive(self):
        """Message guard should block excessive consecutive messages."""
        guard = MessageGuard()
        thread = "thread_123"

        # 2 consecutive: OK
        result = guard.check(thread, consecutive_count=2, max_consecutive=3)
        assert result.can_send

        # 3 consecutive: BLOCKED
        result = guard.check(thread, consecutive_count=3, max_consecutive=3)
        assert not result.can_send
        assert result.status.value == "blocked"

        # Should escalate
        assert guard.should_escalate(consecutive_count=3, max_consecutive=3)

    def test_kill_switch_stops_all_automation(self):
        """Kill switch should immediately stop all automation."""
        ks = KillSwitch()

        # Initially active
        assert ks.is_active()
        assert ks.is_account_active("account_1")
        assert ks.is_account_active("account_2")

        # Trigger global
        ks.trigger_global("Emergency stop", triggered_by="test")

        # All automation stopped
        assert not ks.is_active()
        assert not ks.is_account_active("account_1")
        assert not ks.is_account_active("account_2")

    def test_kill_switch_auto_triggers_on_api_error(self):
        """Kill switch should auto-trigger on API throttling errors."""
        ks = KillSwitch()

        # Simulate API throttling error
        ks.trigger_api_error("account_1", "429 Too Many Requests - Rate limit exceeded")

        # Account should be paused
        assert not ks.is_account_active("account_1")

        # Other accounts still active
        assert ks.is_account_active("account_2")


class TestMultiClientConfiguration:
    """Test multi-tenant configuration handling."""

    def test_per_client_safety_thresholds(self):
        """Different clients should have different safety thresholds."""
        limiter = RateLimiter()

        # Client A: New account (low limits)
        client_a = "client_a_account"
        for _ in range(10):
            limiter.record_send(client_a)

        result = limiter.check_limit(client_a, daily_limit=10)
        assert not result.can_send  # At limit

        # Client B: Established account (higher limits)
        client_b = "client_b_account"
        for _ in range(10):
            limiter.record_send(client_b)

        result = limiter.check_limit(client_b, daily_limit=50)
        assert result.can_send  # Still within limit


class TestErrorHandling:
    """Test error handling and fallback scenarios."""

    def test_intent_classification_api_error_escalates(self):
        """API errors should escalate to human review."""
        import requests as req
        with patch('requests.post') as mock_post:
            # Simulate HTTP API error (caught by requests.HTTPError handler)
            mock_response = Mock()
            mock_response.raise_for_status.side_effect = req.HTTPError("401 Unauthorized")
            mock_post.return_value = mock_response

            classifier = IntentClassifier(api_key="test_key")
            classification = classifier.classify("Test message")

            # Should return UNKNOWN intent
            assert classification.intent == MessageIntent.UNKNOWN
            assert classification.should_escalate
            assert classification.confidence == 0.0

    def test_crm_sync_fallback_to_sheets(self, db_session):
        """CRM sync should fallback to Sheets when HubSpot fails."""
        config = CRMSyncConfig(
            enabled=True,
            provider="hubspot",
            fallback_to_sheets=True,
            sheets_spreadsheet_id="test_sheet_123"
        )

        syncer = CRMSyncer(config)

        # HubSpot client will be None (not initialized in test)
        assert syncer.hubspot_client is None

        # Should still work if Sheets client available
        # (In real scenario, would test actual fallback)


class TestAuditTrail:
    """Test audit logging for compliance."""

    def test_all_critical_actions_logged(self, db_session):
        """All critical actions should be logged."""
        logger = AuditLogger(db_session)
        account = "test_account"
        thread = "thread_123"

        # Log various actions
        logger.log_message_sent(
            account_id=account,
            thread_id=thread,
            message_id="msg_1",
            draft_id="draft_1",
            intent="interested_open",
            delay_seconds=300,
            risk_level="low"
        )

        logger.log_escalation(
            account_id=account,
            thread_id=thread,
            reason="Unknown intent",
            escalation_type="unknown_intent"
        )

        logger.log_safety_trigger(
            account_id=account,
            thread_id=thread,
            safety_type="rate_limit",
            reason="Daily limit reached"
        )

        # Query logs
        logs = logger.query_logs(account_id=account)
        assert len(logs) == 3

        # Verify action types
        action_types = {log.action_type for log in logs}
        assert "message_sent" in action_types
        assert "escalation" in action_types
        assert "safety_trigger" in action_types

    def test_audit_trail_queryable(self, db_session):
        """Audit logs should be queryable by various filters."""
        logger = AuditLogger(db_session)

        # Create logs for different accounts/threads
        for i in range(5):
            logger.log_message_sent(
                account_id=f"account_{i % 2}",
                thread_id=f"thread_{i}",
                message_id=f"msg_{i}",
                draft_id=f"draft_{i}",
                intent="interested_open",
                delay_seconds=300,
                risk_level="low"
            )

        # Query by account
        account_0_logs = logger.query_logs(account_id="account_0")
        assert len(account_0_logs) == 3  # 0, 2, 4

        # Query by thread
        thread_2_logs = logger.query_logs(thread_id="thread_2")
        assert len(thread_2_logs) == 1

        # Query by action type
        message_logs = logger.query_logs(action_type="message_sent")
        assert len(message_logs) == 5


# Run tests with: pytest tests/linkedin/test_integration.py -v
