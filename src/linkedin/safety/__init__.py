"""
LinkedIn Safety Features

Per spec Section 10: 10-section safety framework to prevent account restrictions.

CRITICAL (P0) Safety Features:
- Response delays (2-30 min with jitter)
- Rate limiting (daily/hourly per account)
- Consecutive message guards (max 2-3)
- Kill switch (global + per-account)
"""

from .delay_manager import DelayManager, calculate_delay
from .rate_limiter import RateLimiter, RateLimitStatus
from .message_guard import MessageGuard, GuardStatus
from .kill_switch import KillSwitch, KillSwitchStatus
from .response_delayer import ResponseDelayer
from .message_filter import MessageFilter
from .approval_queue import ApprovalQueue

__all__ = [
    "DelayManager",
    "calculate_delay",
    "RateLimiter",
    "RateLimitStatus",
    "MessageGuard",
    "GuardStatus",
    "KillSwitch",
    "KillSwitchStatus",
    "ResponseDelayer",
    "MessageFilter",
    "ApprovalQueue",
]
