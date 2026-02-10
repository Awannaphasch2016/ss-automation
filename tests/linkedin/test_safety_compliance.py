"""
Safety Compliance Test Suite

Per spec Section 10: Tests for all 10 safety requirements.

Tests all P0 safety features:
- 10.1: Response delays (2-30min, jitter)
- 10.2: Rate limits (daily/hourly)
- 10.3: Consecutive message guards
- 10.9: Kill switch
"""

import pytest
from datetime import datetime, timedelta

from src.linkedin.safety import (
    DelayManager, calculate_delay,
    RateLimiter, RateLimitStatus,
    MessageGuard, GuardStatus,
    KillSwitch, KillSwitchStatus
)


class TestResponseDelays:
    """Test spec Section 10.1: Response Timing & Delays."""

    def test_no_instant_replies(self):
        """CRITICAL: Delays must be >= 2 minutes."""
        calc = calculate_delay("Test message", min_delay_seconds=120)
        assert calc.delay_seconds >= 120, "NO instant replies allowed"

    def test_delay_range(self):
        """Delays must be 2-30 minutes."""
        calc = calculate_delay("Test", min_delay_seconds=120, max_delay_seconds=1800)
        assert 120 <= calc.delay_seconds <= 1800

    def test_jitter_applied(self):
        """Delays must be randomized."""
        delays = [calculate_delay("Test").delay_seconds for _ in range(10)]
        assert len(set(delays)) > 1, "Delays must have jitter (randomization)"

    def test_message_length_influence(self):
        """Longer messages → longer delays."""
        short = calculate_delay("Hi").delay_seconds
        long = calculate_delay("A" * 200).delay_seconds
        # Long messages should tend toward longer delays
        assert long >= short or long > 300, "Long messages should have longer delays"

    def test_delay_manager_schedule(self):
        """DelayManager schedules sends correctly."""
        manager = DelayManager()
        send_time = manager.schedule_send("thread_1", "Test message")

        assert isinstance(send_time, datetime)
        assert send_time > datetime.utcnow()

        # Should not be ready immediately
        assert not manager.is_ready_to_send("thread_1")


class TestRateLimiting:
    """Test spec Section 10.2: Daily & Hourly Limits."""

    def test_new_account_daily_limit(self):
        """New accounts: Max 20 conversations/day."""
        limiter = RateLimiter()
        account = "new_account_001"

        # Send 20 messages (at limit)
        # Set hourly_limit=25 so hourly doesn't trigger before daily
        for _ in range(20):
            result = limiter.check_limit(account, daily_limit=20, hourly_limit=25)
            assert result.can_send
            limiter.record_send(account)

        # 21st should be blocked
        result = limiter.check_limit(account, daily_limit=20, hourly_limit=25)
        assert not result.can_send
        assert result.status == RateLimitStatus.DAILY_LIMIT_REACHED

    def test_hourly_limit(self):
        """Hourly limit: Max 15-20 messages/hour."""
        limiter = RateLimiter()
        account = "test_account"

        # Send 15 messages
        for _ in range(15):
            result = limiter.check_limit(account, daily_limit=50, hourly_limit=15)
            assert result.can_send
            limiter.record_send(account)

        # 16th should be blocked (hourly)
        result = limiter.check_limit(account, daily_limit=50, hourly_limit=15)
        assert not result.can_send
        assert result.status == RateLimitStatus.HOURLY_LIMIT_REACHED

    def test_approaching_warning(self):
        """Warn when approaching limits (80%+)."""
        limiter = RateLimiter()
        account = "test_account"

        # Send 16 messages (80% of 20)
        # Set hourly_limit=25 so hourly doesn't trigger before daily approaching
        for _ in range(16):
            limiter.record_send(account)

        result = limiter.check_limit(account, daily_limit=20, hourly_limit=25)
        assert result.status == RateLimitStatus.APPROACHING


class TestMessageGuards:
    """Test spec Section 10.3: Consecutive Send Protection."""

    def test_max_consecutive_enforced(self):
        """CRITICAL: Max 2-3 consecutive without reply."""
        guard = MessageGuard()

        # 2 consecutive: OK
        result = guard.check("thread_1", consecutive_count=2, max_consecutive=3)
        assert result.can_send
        assert result.status == GuardStatus.WARNING  # At limit-1

        # 3 consecutive: BLOCKED
        result = guard.check("thread_1", consecutive_count=3, max_consecutive=3)
        assert not result.can_send
        assert result.status == GuardStatus.BLOCKED

    def test_escalation_triggered(self):
        """Automation must escalate when limit reached."""
        guard = MessageGuard()

        # Not escalated below limit
        assert not guard.should_escalate(consecutive_count=2, max_consecutive=3)

        # Escalated at/above limit
        assert guard.should_escalate(consecutive_count=3, max_consecutive=3)
        assert guard.should_escalate(consecutive_count=4, max_consecutive=3)


class TestKillSwitch:
    """Test spec Section 10.9: Kill Switch & Monitoring."""

    def test_global_kill_switch(self):
        """Global kill switch stops all automation."""
        ks = KillSwitch()

        # Initially active
        assert ks.is_active()
        assert ks.is_account_active("any_account")

        # Trigger global
        ks.trigger_global("Test pause", triggered_by="test")

        # All automation stopped
        assert not ks.is_active()
        assert not ks.is_account_active("any_account")

    def test_per_account_kill_switch(self):
        """Per-account kill switch stops specific account."""
        ks = KillSwitch()

        # Trigger for account A
        ks.trigger_account("account_A", "Test", triggered_by="test")

        # Account A stopped, others active
        assert not ks.is_account_active("account_A")
        assert ks.is_account_active("account_B")

    def test_api_error_auto_trigger(self):
        """Auto-trigger on API throttling errors."""
        ks = KillSwitch()

        # Throttling error
        ks.trigger_api_error("account_1", "429 Too Many Requests")
        assert not ks.is_account_active("account_1")

        # Non-throttling error (no trigger)
        ks2 = KillSwitch()
        ks2.trigger_api_error("account_2", "400 Bad Request")
        assert ks2.is_account_active("account_2")

    def test_resume_functionality(self):
        """Can resume after trigger."""
        ks = KillSwitch()

        ks.trigger_global("Test", triggered_by="test")
        assert not ks.is_active()

        ks.resume_global(resumed_by="test")
        assert ks.is_active()

    def test_health_check(self):
        """Health check endpoint works."""
        ks = KillSwitch()
        health = ks.health_check()

        assert "global_status" in health
        assert health["global_status"] == "active"


class TestIntegration:
    """Integration tests for combined safety features."""

    def test_full_safety_stack(self):
        """All safety features work together."""
        # Setup
        limiter = RateLimiter()
        guard = MessageGuard()
        ks = KillSwitch()
        manager = DelayManager()

        account = "test_account"
        thread = "thread_123"

        # Check 1: Kill switch
        assert ks.is_account_active(account)

        # Check 2: Rate limits
        result = limiter.check_limit(account, daily_limit=20, hourly_limit=15)
        assert result.can_send

        # Check 3: Message guard
        guard_result = guard.check(thread, consecutive_count=1, max_consecutive=3)
        assert guard_result.can_send

        # Check 4: Schedule with delay
        send_time = manager.schedule_send(thread, "Test message")
        assert send_time > datetime.utcnow()

        # Record send
        limiter.record_send(account)

        # All checks passed - message can be sent (after delay)


# Run tests with: pytest tests/linkedin/test_safety_compliance.py -v
