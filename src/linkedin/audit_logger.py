"""
Audit Logging System

Per spec Section 10.10 (Observability):
- Log all automation decisions
- Track message sends, escalations, safety triggers
- Persist to database for compliance
- Support audit trail queries

Per spec Section 9 (Database):
- Use AuditLog model from schemas
- Store in SQLite/PostgreSQL
- Index by account, thread, timestamp
"""

import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from .models import AuditLogORM
from .schemas import AuditLog

logger = logging.getLogger(__name__)


class AuditLogger:
    """
    Audit logger for LinkedIn automation decisions.

    Logs all critical operations:
    - Message sends (with delay, draft variant)
    - Escalations (with reason)
    - Safety triggers (rate limits, kill switch, guards)
    - CRM syncs
    - Config changes
    - Manual overrides
    """

    def __init__(self, db_session: Session):
        """
        Initialize audit logger.

        Args:
            db_session: Database session for persistence
        """
        self.db = db_session

    def log_message_sent(
        self,
        account_id: str,
        thread_id: str,
        message_id: str,
        draft_id: str,
        intent: str,
        delay_seconds: int,
        risk_level: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """
        Log automated message send.

        Args:
            account_id: Unipile account ID
            thread_id: Thread ID
            message_id: Message ID sent
            draft_id: Draft variant ID used
            intent: Intent responded to
            delay_seconds: Delay applied before send
            risk_level: Risk level of draft
            metadata: Additional context

        Returns:
            AuditLog entry
        """
        return self._create_audit_log(
            action_type="message_sent",
            account_id=account_id,
            thread_id=thread_id,
            details={
                "message_id": message_id,
                "draft_id": draft_id,
                "intent": intent,
                "delay_seconds": delay_seconds,
                "risk_level": risk_level,
                **(metadata or {})
            }
        )

    def log_escalation(
        self,
        account_id: str,
        thread_id: str,
        reason: str,
        escalation_type: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """
        Log escalation to human.

        Args:
            account_id: Unipile account ID
            thread_id: Thread ID
            reason: Reason for escalation
            escalation_type: Type (unknown_intent, high_risk, consecutive_limit, manual)
            metadata: Additional context

        Returns:
            AuditLog entry
        """
        return self._create_audit_log(
            action_type="escalation",
            account_id=account_id,
            thread_id=thread_id,
            details={
                "reason": reason,
                "escalation_type": escalation_type,
                **(metadata or {})
            }
        )

    def log_safety_trigger(
        self,
        account_id: str,
        thread_id: Optional[str],
        safety_type: str,
        reason: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """
        Log safety feature trigger.

        Args:
            account_id: Unipile account ID
            thread_id: Thread ID (if applicable)
            safety_type: Type (rate_limit, kill_switch, message_guard, delay)
            reason: Reason for trigger
            metadata: Additional context

        Returns:
            AuditLog entry
        """
        return self._create_audit_log(
            action_type="safety_trigger",
            account_id=account_id,
            thread_id=thread_id,
            details={
                "safety_type": safety_type,
                "reason": reason,
                **(metadata or {})
            }
        )

    def log_crm_sync(
        self,
        account_id: str,
        thread_id: str,
        crm_provider: str,
        contact_id: str,
        operation: str,
        success: bool,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """
        Log CRM sync operation.

        Args:
            account_id: Unipile account ID
            thread_id: Thread ID
            crm_provider: CRM provider (hubspot, sheets)
            contact_id: Contact ID in CRM
            operation: Operation (create, update)
            success: Whether sync succeeded
            metadata: Additional context

        Returns:
            AuditLog entry
        """
        return self._create_audit_log(
            action_type="crm_sync",
            account_id=account_id,
            thread_id=thread_id,
            details={
                "crm_provider": crm_provider,
                "contact_id": contact_id,
                "operation": operation,
                "success": success,
                **(metadata or {})
            }
        )

    def log_config_change(
        self,
        account_id: str,
        changed_by: str,
        config_field: str,
        old_value: Any,
        new_value: Any,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """
        Log configuration change.

        Args:
            account_id: Unipile account ID
            changed_by: User/system that made change
            config_field: Field changed
            old_value: Old value
            new_value: New value
            metadata: Additional context

        Returns:
            AuditLog entry
        """
        return self._create_audit_log(
            action_type="config_change",
            account_id=account_id,
            thread_id=None,
            details={
                "changed_by": changed_by,
                "config_field": config_field,
                "old_value": str(old_value),
                "new_value": str(new_value),
                **(metadata or {})
            }
        )

    def log_manual_override(
        self,
        account_id: str,
        thread_id: str,
        override_type: str,
        performed_by: str,
        reason: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """
        Log manual override by human.

        Args:
            account_id: Unipile account ID
            thread_id: Thread ID
            override_type: Type (draft_edited, draft_approved, draft_rejected, automation_paused)
            performed_by: User who performed override
            reason: Reason for override
            metadata: Additional context

        Returns:
            AuditLog entry
        """
        return self._create_audit_log(
            action_type="manual_override",
            account_id=account_id,
            thread_id=thread_id,
            details={
                "override_type": override_type,
                "performed_by": performed_by,
                "reason": reason,
                **(metadata or {})
            }
        )

    def log_draft_generation(
        self,
        account_id: str,
        thread_id: str,
        intent: str,
        num_variants: int,
        risk_levels: List[str],
        metadata: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """
        Log draft generation.

        Args:
            account_id: Unipile account ID
            thread_id: Thread ID
            intent: Classified intent
            num_variants: Number of variants generated
            risk_levels: Risk levels of all variants
            metadata: Additional context

        Returns:
            AuditLog entry
        """
        return self._create_audit_log(
            action_type="draft_generation",
            account_id=account_id,
            thread_id=thread_id,
            details={
                "intent": intent,
                "num_variants": num_variants,
                "risk_levels": risk_levels,
                **(metadata or {})
            }
        )

    def _create_audit_log(
        self,
        action_type: str,
        account_id: str,
        thread_id: Optional[str],
        details: Dict[str, Any]
    ) -> AuditLog:
        """
        Create and persist audit log entry.

        Args:
            action_type: Type of action
            account_id: Unipile account ID
            thread_id: Thread ID (optional)
            details: Action details

        Returns:
            AuditLog entry
        """
        # Create ORM model
        log_orm = AuditLogORM(
            action_type=action_type,
            unipile_account_id=account_id,
            thread_id=thread_id,
            details=details,
            created_at=datetime.utcnow()
        )

        # Persist to database
        try:
            self.db.add(log_orm)
            self.db.commit()
            self.db.refresh(log_orm)

            # Convert to Pydantic model
            audit_log = AuditLog(
                id=log_orm.id,
                action_type=log_orm.action_type,
                unipile_account_id=log_orm.unipile_account_id,
                thread_id=log_orm.thread_id,
                details=log_orm.details,
                created_at=log_orm.created_at
            )

            logger.info(
                f"Audit log created: {action_type}",
                extra={
                    "action_type": action_type,
                    "account_id": account_id,
                    "thread_id": thread_id,
                    "audit_log_id": audit_log.id
                }
            )

            return audit_log

        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to create audit log: {e}", exc_info=True)
            raise

    def query_logs(
        self,
        account_id: Optional[str] = None,
        thread_id: Optional[str] = None,
        action_type: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[AuditLog]:
        """
        Query audit logs with filters.

        Args:
            account_id: Filter by account ID
            thread_id: Filter by thread ID
            action_type: Filter by action type
            start_time: Filter by start time
            end_time: Filter by end time
            limit: Max results to return

        Returns:
            List of matching audit logs
        """
        query = self.db.query(AuditLogORM)

        # Apply filters
        if account_id:
            query = query.filter(AuditLogORM.unipile_account_id == account_id)
        if thread_id:
            query = query.filter(AuditLogORM.thread_id == thread_id)
        if action_type:
            query = query.filter(AuditLogORM.action_type == action_type)
        if start_time:
            query = query.filter(AuditLogORM.created_at >= start_time)
        if end_time:
            query = query.filter(AuditLogORM.created_at <= end_time)

        # Order by most recent first
        query = query.order_by(AuditLogORM.created_at.desc())

        # Limit results
        query = query.limit(limit)

        # Execute query
        results = query.all()

        # Convert to Pydantic models
        return [
            AuditLog(
                id=log.id,
                action_type=log.action_type,
                unipile_account_id=log.unipile_account_id,
                thread_id=log.thread_id,
                details=log.details,
                created_at=log.created_at
            )
            for log in results
        ]

    def get_account_activity_summary(
        self,
        account_id: str,
        days: int = 7
    ) -> Dict[str, Any]:
        """
        Get activity summary for account.

        Args:
            account_id: Unipile account ID
            days: Number of days to look back

        Returns:
            Summary dict with counts by action type
        """
        start_time = datetime.utcnow() - timedelta(days=days)

        logs = self.query_logs(
            account_id=account_id,
            start_time=start_time,
            limit=10000  # High limit for summary
        )

        # Count by action type
        action_counts = {}
        for log in logs:
            action_counts[log.action_type] = action_counts.get(log.action_type, 0) + 1

        # Extract specific metrics
        messages_sent = action_counts.get("message_sent", 0)
        escalations = action_counts.get("escalation", 0)
        safety_triggers = action_counts.get("safety_trigger", 0)
        crm_syncs = action_counts.get("crm_sync", 0)

        return {
            "account_id": account_id,
            "period_days": days,
            "total_actions": len(logs),
            "messages_sent": messages_sent,
            "escalations": escalations,
            "safety_triggers": safety_triggers,
            "crm_syncs": crm_syncs,
            "action_counts": action_counts,
            "first_action": logs[-1].created_at if logs else None,
            "last_action": logs[0].created_at if logs else None
        }
