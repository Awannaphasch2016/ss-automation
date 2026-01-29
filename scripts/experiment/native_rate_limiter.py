"""
Simple rate limiter implementation using sliding window algorithm.
Limits requests to N per minute per client IP.
"""

import time
from collections import defaultdict
from threading import Lock
from typing import Dict, List


class RateLimiter:
    """
    Rate limiter that allows N requests per minute per client IP.
    Uses sliding window algorithm for accurate rate limiting.
    """

    def __init__(self, requests_per_minute: int = 60):
        """
        Initialize the rate limiter.

        Args:
            requests_per_minute: Maximum number of requests allowed per minute per IP.
        """
        if requests_per_minute <= 0:
            raise ValueError("requests_per_minute must be positive")

        self._requests_per_minute = requests_per_minute
        self._window_size = 60.0  # 1 minute in seconds
        self._requests: Dict[str, List[float]] = defaultdict(list)
        self._lock = Lock()

    def is_allowed(self, client_ip: str) -> bool:
        """
        Check if a request from the given client IP is allowed.

        Args:
            client_ip: The client's IP address.

        Returns:
            True if the request is allowed, False if rate limited.
        """
        if not client_ip:
            raise ValueError("client_ip cannot be empty")

        current_time = time.time()
        window_start = current_time - self._window_size

        with self._lock:
            # Remove expired timestamps
            self._requests[client_ip] = [
                ts for ts in self._requests[client_ip] if ts > window_start
            ]

            # Check if under limit
            if len(self._requests[client_ip]) < self._requests_per_minute:
                self._requests[client_ip].append(current_time)
                return True

            return False

    def get_remaining(self, client_ip: str) -> int:
        """
        Get the number of remaining requests allowed for the client IP.

        Args:
            client_ip: The client's IP address.

        Returns:
            Number of remaining requests in the current window.
        """
        current_time = time.time()
        window_start = current_time - self._window_size

        with self._lock:
            # Count valid timestamps
            valid_requests = sum(
                1 for ts in self._requests.get(client_ip, []) if ts > window_start
            )
            return max(0, self._requests_per_minute - valid_requests)

    def reset(self, client_ip: str = None) -> None:
        """
        Reset rate limit tracking for a specific IP or all IPs.

        Args:
            client_ip: If provided, reset only this IP. Otherwise reset all.
        """
        with self._lock:
            if client_ip:
                self._requests.pop(client_ip, None)
            else:
                self._requests.clear()


# --- Unit Tests ---

import unittest
from unittest.mock import patch


class TestRateLimiter(unittest.TestCase):
    """Unit tests for RateLimiter class."""

    def test_allows_requests_under_limit(self):
        """Requests under the limit should be allowed."""
        limiter = RateLimiter(requests_per_minute=5)
        client_ip = "192.168.1.1"

        for _ in range(5):
            self.assertTrue(limiter.is_allowed(client_ip))

    def test_blocks_requests_over_limit(self):
        """Requests over the limit should be blocked."""
        limiter = RateLimiter(requests_per_minute=3)
        client_ip = "192.168.1.1"

        # Use up the limit
        for _ in range(3):
            self.assertTrue(limiter.is_allowed(client_ip))

        # Next request should be blocked
        self.assertFalse(limiter.is_allowed(client_ip))

    def test_different_ips_tracked_separately(self):
        """Different client IPs should have separate limits."""
        limiter = RateLimiter(requests_per_minute=2)
        ip1 = "192.168.1.1"
        ip2 = "192.168.1.2"

        # Use up limit for ip1
        self.assertTrue(limiter.is_allowed(ip1))
        self.assertTrue(limiter.is_allowed(ip1))
        self.assertFalse(limiter.is_allowed(ip1))

        # ip2 should still be allowed
        self.assertTrue(limiter.is_allowed(ip2))

    def test_window_expiration(self):
        """Old requests should expire after the window."""
        limiter = RateLimiter(requests_per_minute=2)
        client_ip = "192.168.1.1"

        # Mock time to simulate window expiration
        with patch("time.time") as mock_time:
            # Initial time
            mock_time.return_value = 1000.0

            # Use up the limit
            self.assertTrue(limiter.is_allowed(client_ip))
            self.assertTrue(limiter.is_allowed(client_ip))
            self.assertFalse(limiter.is_allowed(client_ip))

            # Move time forward by 61 seconds (past the 60s window)
            mock_time.return_value = 1061.0

            # Should be allowed again
            self.assertTrue(limiter.is_allowed(client_ip))

    def test_get_remaining(self):
        """get_remaining should return correct count."""
        limiter = RateLimiter(requests_per_minute=5)
        client_ip = "192.168.1.1"

        self.assertEqual(limiter.get_remaining(client_ip), 5)

        limiter.is_allowed(client_ip)
        self.assertEqual(limiter.get_remaining(client_ip), 4)

        limiter.is_allowed(client_ip)
        limiter.is_allowed(client_ip)
        self.assertEqual(limiter.get_remaining(client_ip), 2)

    def test_reset_specific_ip(self):
        """reset should clear tracking for specific IP."""
        limiter = RateLimiter(requests_per_minute=2)
        ip1 = "192.168.1.1"
        ip2 = "192.168.1.2"

        # Use up limits
        limiter.is_allowed(ip1)
        limiter.is_allowed(ip1)
        limiter.is_allowed(ip2)
        limiter.is_allowed(ip2)

        # Reset only ip1
        limiter.reset(ip1)

        # ip1 should have full limit, ip2 should still be blocked
        self.assertEqual(limiter.get_remaining(ip1), 2)
        self.assertEqual(limiter.get_remaining(ip2), 0)

    def test_reset_all(self):
        """reset without args should clear all tracking."""
        limiter = RateLimiter(requests_per_minute=2)

        limiter.is_allowed("192.168.1.1")
        limiter.is_allowed("192.168.1.2")

        limiter.reset()

        self.assertEqual(limiter.get_remaining("192.168.1.1"), 2)
        self.assertEqual(limiter.get_remaining("192.168.1.2"), 2)

    def test_invalid_requests_per_minute(self):
        """Should raise ValueError for invalid requests_per_minute."""
        with self.assertRaises(ValueError):
            RateLimiter(requests_per_minute=0)

        with self.assertRaises(ValueError):
            RateLimiter(requests_per_minute=-1)

    def test_empty_client_ip(self):
        """Should raise ValueError for empty client IP."""
        limiter = RateLimiter(requests_per_minute=5)

        with self.assertRaises(ValueError):
            limiter.is_allowed("")

        with self.assertRaises(ValueError):
            limiter.is_allowed(None)


if __name__ == "__main__":
    unittest.main()
