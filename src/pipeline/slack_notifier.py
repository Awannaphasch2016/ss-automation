"""
Pipeline Slack Notifier

Sends pipeline progress updates to Slack via webhook.
Follows the pattern established in src/linkedin/review_system.py.
"""

import logging
from typing import Optional

import requests

logger = logging.getLogger(__name__)


class PipelineSlackNotifier:
    """Send pipeline progress notifications to Slack."""

    STATUS_EMOJI = {
        "In Progress": "\U0001F504",  # 🔄
        "Completed": "\u2705",  # ✅
        "Failed": "\u274C",  # ❌
        "Skipped": "\u23ED\uFE0F",  # ⏭️
        "Loaded": "\U0001F4C2",  # 📂
    }

    def __init__(self, webhook_url: str):
        """
        Initialize Slack notifier.

        Args:
            webhook_url: Slack webhook URL for sending messages.
        """
        if not webhook_url:
            raise ValueError("webhook_url is required")
        self.webhook_url = webhook_url

    def notify(
        self,
        client_name: str,
        step: str,
        status: str,
        details: str = "",
        data_link: Optional[str] = None,
    ) -> bool:
        """
        Send step notification to Slack.

        Args:
            client_name: Client name for the pipeline run.
            step: Step name (e.g., "Step 1: Extract Brief").
            status: Status string (In Progress, Completed, Failed, Skipped, Loaded).
            details: Optional details about the step.
            data_link: Optional URL to the output data.

        Returns:
            True if sent successfully, False otherwise.
        """
        emoji = self.STATUS_EMOJI.get(status, "\U0001F4CB")  # 📋 default

        # Build message text
        text = f"{emoji} *{client_name}* | {step}: {status}"
        if details:
            text += f"\n>{details}"
        if data_link and data_link != "-" and data_link != "(from saved file)":
            text += f"\n<{data_link}|View>"

        payload = {"text": text}

        try:
            response = requests.post(
                self.webhook_url,
                json=payload,
                timeout=5,
            )
            response.raise_for_status()
            logger.debug(f"Slack notification sent: {step} - {status}")
            return True
        except requests.exceptions.Timeout:
            logger.warning(f"Slack notification timed out: {step}")
            return False
        except requests.exceptions.RequestException as e:
            logger.warning(f"Failed to send Slack notification: {e}")
            return False

    def notify_pipeline_start(
        self,
        client_name: str,
        start_from_step: int = 1,
    ) -> bool:
        """
        Send pipeline start notification.

        Args:
            client_name: Client name for the pipeline run.
            start_from_step: Step number to start from (1-7).

        Returns:
            True if sent successfully, False otherwise.
        """
        emoji = "\U0001F680"  # 🚀
        if start_from_step > 1:
            text = f"{emoji} *Pipeline Starting: {client_name}* (resuming from step {start_from_step})"
        else:
            text = f"{emoji} *Pipeline Starting: {client_name}*"

        payload = {"text": text}

        try:
            response = requests.post(self.webhook_url, json=payload, timeout=5)
            response.raise_for_status()
            logger.debug(f"Slack pipeline start notification sent: {client_name}")
            return True
        except requests.exceptions.RequestException as e:
            logger.warning(f"Failed to send Slack start notification: {e}")
            return False

    def notify_pipeline_complete(
        self,
        client_name: str,
        success: bool,
        duration_ms: int,
        workspace_url: Optional[str] = None,
        ads_manager_url: Optional[str] = None,
        google_ads_url: Optional[str] = None,
    ) -> bool:
        """
        Send pipeline completion summary.

        Args:
            client_name: Client name for the pipeline run.
            success: Whether the pipeline completed successfully.
            duration_ms: Total duration in milliseconds.
            workspace_url: Optional Google Drive workspace URL.
            ads_manager_url: Optional Meta Ads Manager URL.
            google_ads_url: Optional Google Ads URL.

        Returns:
            True if sent successfully, False otherwise.
        """
        emoji = "\U0001F389" if success else "\U0001F4A5"  # 🎉 or 💥
        status = "Complete" if success else "Failed"
        duration_sec = duration_ms / 1000

        text = f"{emoji} *Pipeline {status}: {client_name}* ({duration_sec:.1f}s)"

        if workspace_url:
            text += f"\n\u2022 <{workspace_url}|Drive Workspace>"
        if ads_manager_url:
            text += f"\n\u2022 <{ads_manager_url}|Meta Ads Manager>"
        if google_ads_url:
            text += f"\n\u2022 <{google_ads_url}|Google Ads>"

        payload = {"text": text}

        try:
            response = requests.post(self.webhook_url, json=payload, timeout=5)
            response.raise_for_status()
            logger.debug(f"Slack completion notification sent: {client_name}")
            return True
        except requests.exceptions.RequestException as e:
            logger.warning(f"Failed to send Slack completion notification: {e}")
            return False
