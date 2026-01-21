"""
Kill Switch & Monitoring

Per spec Section 10.9 (Kill Switch):
CRITICAL REQUIREMENTS:

Global and per-account kill switch required.

Automation must stop immediately if:
- API errors indicate throttling or blocking
- Unusual activity warnings occur

Alerts (Slack/email) on:
- Any safety-related stop
- Rate limit warnings
- API errors
"""

import logging
from enum import Enum
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class KillSwitchStatus(str, Enum):
    """Kill switch status."""
    ACTIVE = "active"  # Automation running
    PAUSED_GLOBAL = "paused_global"  # Global kill switch triggered
    PAUSED_ACCOUNT = "paused_account"  # Per-account kill switch triggered
    PAUSED_API_ERROR = "paused_api_error"  # Paused due to API errors
    PAUSED_MANUAL = "paused_manual"  # Manually paused


class KillSwitchState(BaseModel):
    """Kill switch state."""
    status: KillSwitchStatus = Field(..., description="Current status")
    reason: Optional[str] = Field(None, description="Reason for pause")
    triggered_at: Optional[datetime] = Field(None, description="When kill switch was triggered")
    triggered_by: Optional[str] = Field(None, description="Who/what triggered it")


class KillSwitch:
    """
    Global and per-account kill switch.

    Per spec Section 10.9:
    - Global kill switch (stops all automation)
    - Per-account kill switch (stops specific account)
    - Auto-trigger on API throttling/blocking
    - Alert on trigger

    Usage:
        kill_switch = KillSwitch()

        # Check if automation can run
        if kill_switch.is_active():
            # Run automation
            pass

        # Trigger kill switch
        kill_switch.trigger_global("API throttling detected")

        # Check specific account
        if kill_switch.is_account_active(account_id):
            # Send message
            pass
    """

    def __init__(self):
        """Initialize kill switch."""
        # Global state
        self._global_state = KillSwitchState(
            status=KillSwitchStatus.ACTIVE,
            reason=None,
            triggered_at=None,
            triggered_by=None
        )

        # Per-account state
        self._account_states: dict[str, KillSwitchState] = {}

    def is_active(self) -> bool:
        """
        Check if automation is globally active.

        Returns:
            True if active, False if paused
        """
        return self._global_state.status == KillSwitchStatus.ACTIVE

    def is_account_active(self, account_id: str) -> bool:
        """
        Check if automation is active for a specific account.

        Args:
            account_id: Unipile account ID

        Returns:
            True if active, False if paused
        """
        # Check global first
        if not self.is_active():
            return False

        # Check account-specific
        if account_id not in self._account_states:
            return True  # No account-specific pause

        return self._account_states[account_id].status == KillSwitchStatus.ACTIVE

    def trigger_global(self, reason: str, triggered_by: str = "system") -> None:
        """
        Trigger global kill switch (stops all automation).

        Args:
            reason: Reason for triggering
            triggered_by: Who/what triggered it
        """
        self._global_state = KillSwitchState(
            status=KillSwitchStatus.PAUSED_GLOBAL,
            reason=reason,
            triggered_at=datetime.utcnow(),
            triggered_by=triggered_by
        )

        logger.critical(
            f"GLOBAL KILL SWITCH TRIGGERED: {reason}",
            extra={
                "reason": reason,
                "triggered_by": triggered_by,
                "triggered_at": self._global_state.triggered_at.isoformat()
            }
        )

        # TODO: Send Slack/email alert
        self._send_alert("Global kill switch triggered", reason)

    def trigger_account(
        self,
        account_id: str,
        reason: str,
        triggered_by: str = "system"
    ) -> None:
        """
        Trigger per-account kill switch.

        Args:
            account_id: Unipile account ID
            reason: Reason for triggering
            triggered_by: Who/what triggered it
        """
        self._account_states[account_id] = KillSwitchState(
            status=KillSwitchStatus.PAUSED_ACCOUNT,
            reason=reason,
            triggered_at=datetime.utcnow(),
            triggered_by=triggered_by
        )

        logger.error(
            f"Account kill switch triggered for {account_id}: {reason}",
            extra={
                "account_id": account_id,
                "reason": reason,
                "triggered_by": triggered_by
            }
        )

        # TODO: Send Slack/email alert
        self._send_alert(f"Account {account_id} paused", reason)

    def trigger_api_error(self, account_id: str, error_message: str) -> None:
        """
        Auto-trigger kill switch on API errors indicating throttling/blocking.

        Args:
            account_id: Unipile account ID
            error_message: API error message
        """
        # Check if error indicates throttling/blocking
        throttle_indicators = [
            "rate limit",
            "too many requests",
            "throttled",
            "429",
            "503",
            "blocked",
            "suspended"
        ]

        error_lower = error_message.lower()
        is_throttling = any(indicator in error_lower for indicator in throttle_indicators)

        if is_throttling:
            logger.critical(
                f"API throttling detected for account {account_id}: {error_message}",
                extra={"account_id": account_id, "error": error_message}
            )

            self.trigger_account(
                account_id=account_id,
                reason=f"API error: {error_message}",
                triggered_by="auto_api_error"
            )

    def resume_global(self, resumed_by: str = "human") -> None:
        """
        Resume global automation.

        Args:
            resumed_by: Who resumed it
        """
        self._global_state = KillSwitchState(
            status=KillSwitchStatus.ACTIVE,
            reason=None,
            triggered_at=None,
            triggered_by=None
        )

        logger.info(
            f"Global automation resumed by {resumed_by}",
            extra={"resumed_by": resumed_by}
        )

    def resume_account(self, account_id: str, resumed_by: str = "human") -> None:
        """
        Resume automation for a specific account.

        Args:
            account_id: Unipile account ID
            resumed_by: Who resumed it
        """
        if account_id in self._account_states:
            self._account_states[account_id] = KillSwitchState(
                status=KillSwitchStatus.ACTIVE,
                reason=None,
                triggered_at=None,
                triggered_by=None
            )

            logger.info(
                f"Account {account_id} automation resumed by {resumed_by}",
                extra={"account_id": account_id, "resumed_by": resumed_by}
            )

    def get_global_state(self) -> KillSwitchState:
        """Get global kill switch state."""
        return self._global_state

    def get_account_state(self, account_id: str) -> KillSwitchState:
        """
        Get kill switch state for a specific account.

        Args:
            account_id: Unipile account ID

        Returns:
            KillSwitchState (ACTIVE if no account-specific pause)
        """
        return self._account_states.get(
            account_id,
            KillSwitchState(
                status=KillSwitchStatus.ACTIVE,
                reason=None,
                triggered_at=None,
                triggered_by=None
            )
        )

    def _send_alert(self, title: str, message: str) -> None:
        """
        Send alert to Slack/email.

        Args:
            title: Alert title
            message: Alert message
        """
        # TODO: Implement Slack webhook integration
        # TODO: Implement email alerts
        logger.critical(
            f"ALERT: {title} - {message}",
            extra={"alert_title": title, "alert_message": message}
        )

    def health_check(self) -> dict:
        """
        Health check endpoint data.

        Returns:
            Health check dict
        """
        return {
            "global_status": self._global_state.status.value,
            "global_reason": self._global_state.reason,
            "accounts_paused": sum(
                1 for state in self._account_states.values()
                if state.status != KillSwitchStatus.ACTIVE
            ),
            "total_accounts": len(self._account_states)
        }
