"""
LinkedIn Inbox Automation

Full-featured LinkedIn inbox automation with AI reply drafting,
lead routing, CRM sync, and voice-to-task workflows.

Per LinkedIn_Fulfillment_Automation_Spec.md.docx:
- Module A: Inbox Listener & AI Reply Drafting
- Module B: Lead Routing & CRM Sync
- Module C: WhatsApp Voice → Tasks

Safety-first design with:
- Rate limiting (10-50 conversations/day based on account age)
- Response delays (2-30 minutes with jitter)
- Consecutive message guards (max 2-3 without reply)
- Kill switch (global + per-account)
- Audit logging (all sends tracked)
"""

__all__ = ["schemas", "events", "models", "config_loader", "unipile_client"]
