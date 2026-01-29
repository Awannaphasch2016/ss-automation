"""
Rate limiter with thread-safe implementation.

Fixed: Race condition between _cleanup and is_allowed methods.
The fix uses threading.Lock to protect all access to shared state.
"""
import threading
import time
from collections import defaultdict


class FlakyRateLimiter:
    """
    Rate limiter that allows N requests per window per client IP.

    Thread-safe implementation using a lock to protect shared state.
    """

    def __init__(self, max_requests: int = 5, window_seconds: float = 60.0):
        """
        Initialize the rate limiter.

        Args:
            max_requests: Maximum requests allowed per window.
            window_seconds: Time window in seconds.
        """
        if max_requests <= 0:
            raise ValueError("max_requests must be positive")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")

        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict = defaultdict(list)
        self._lock = threading.Lock()  # FIX: Lock protects all access to _requests

    def _cleanup(self, ip: str) -> None:
        """
        Remove expired timestamps for the given IP.

        Thread-safe: Must be called with self._lock held.
        """
        cutoff = time.time() - self.window_seconds
        # FIX: Caller holds lock, so this read-modify-write is safe
        self._requests[ip] = [t for t in self._requests[ip] if t > cutoff]

    def is_allowed(self, ip: str) -> bool:
        """
        Check if a request from the given IP is allowed.

        Args:
            ip: Client IP address.

        Returns:
            True if allowed, False if rate limited.

        Thread-safe: Lock protects cleanup + check + append as atomic operation.
        """
        if not ip:
            raise ValueError("IP address cannot be empty")

        # FIX: Lock makes cleanup + check + append atomic
        with self._lock:
            self._cleanup(ip)

            current = len(self._requests[ip])
            if current < self.max_requests:
                self._requests[ip].append(time.time())
                return True
            return False

    def get_remaining(self, ip: str) -> int:
        """Get remaining requests for the IP in current window."""
        with self._lock:
            cutoff = time.time() - self.window_seconds
            valid = sum(1 for t in self._requests.get(ip, []) if t > cutoff)
            return max(0, self.max_requests - valid)

    def reset(self, ip: str = None) -> None:
        """Reset tracking for specific IP or all IPs."""
        with self._lock:
            if ip:
                self._requests.pop(ip, None)
            else:
                self._requests.clear()
